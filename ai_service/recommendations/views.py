import json
import logging
from django.http import JsonResponse
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from . import graph, lstm_model, rag_chatbot
from .etl import run_full_etl

logger = logging.getLogger(__name__)


def _body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except Exception:
        return {}


@method_decorator(csrf_exempt, name="dispatch")
class TrackEventView(View):
    """POST /api/events/ — record user behavior event into Neo4j."""

    def post(self, request):
        data = _body(request)
        user_id = data.get("user_id")
        product_id = data.get("product_id")
        action = data.get("action", "VIEWED").upper()  # VIEWED | ADDED_TO_CART | PURCHASED
        duration = data.get("duration", 0)
        query_text = data.get("query_text", "")

        if not user_id:
            return JsonResponse({"detail": "user_id required"}, status=400)

        graph.upsert_user(user_id)

        if action == "SEARCHED" and query_text:
            graph.record_search(user_id, query_text)
        elif product_id:
            graph.upsert_product(product_id)
            if action == "VIEWED":
                graph.record_view(user_id, product_id, duration)
            elif action == "ADDED_TO_CART":
                graph.record_cart_add(user_id, product_id)
            elif action == "PURCHASED":
                graph.record_purchase(user_id, product_id, data.get("quantity", 1))

        return JsonResponse({"status": "ok"})


@method_decorator(csrf_exempt, name="dispatch")
class RecommendView(View):
    """GET /api/recommendations/?user_id=X&strategy=hybrid&limit=10"""

    def get(self, request):
        user_id = request.GET.get("user_id")
        strategy = request.GET.get("strategy", "hybrid")
        limit = int(request.GET.get("limit", 10))

        results = []

        if strategy in ("collaborative", "hybrid") and user_id:
            results += graph.get_collaborative_recommendations(user_id, limit=limit)

        if strategy in ("content", "hybrid") and user_id:
            results += graph.get_content_based_recommendations(user_id, limit=limit)

        if strategy == "trending" or not results:
            results = graph.get_trending_products(limit=limit)

        # LSTM boost — prepend LSTM predictions
        if user_id:
            behavior_seq = graph.get_user_behavior_sequence(user_id, limit=50)
            lstm_pids = lstm_model.predict(behavior_seq, top_k=5)
            lstm_items = [{"product_id": pid, "source": "lstm", "score": 100} for pid in lstm_pids]
            results = lstm_items + results

        # Deduplicate
        seen = set()
        unique = []
        for r in results:
            pid = r.get("product_id")
            if pid and pid not in seen:
                seen.add(pid)
                unique.append(r)

        return JsonResponse({"recommendations": unique[:limit]})


@method_decorator(csrf_exempt, name="dispatch")
class SearchView(View):
    """GET /api/search/?q=query&user_id=X"""

    def get(self, request):
        query = request.GET.get("q", "")
        user_id = request.GET.get("user_id")
        limit = int(request.GET.get("limit", 10))

        if not query:
            return JsonResponse({"results": []})

        # Record search event
        if user_id:
            graph.record_search(user_id, query)

        results = graph.search_products_by_query(query, limit=limit)
        return JsonResponse({"results": results, "query": query})


@method_decorator(csrf_exempt, name="dispatch")
class ChatView(View):
    """POST /api/chat/ — RAG chatbot endpoint."""

    def post(self, request):
        data = _body(request)
        message = data.get("message", "").strip()
        user_id = data.get("user_id")
        history = data.get("history", [])

        if not message:
            return JsonResponse({"detail": "message required"}, status=400)

        response = rag_chatbot.chat(message, user_id=user_id, conversation_history=history)
        return JsonResponse(response)


@method_decorator(csrf_exempt, name="dispatch")
class HealthView(View):
    """GET /api/health/ — lightweight readiness probe."""

    def get(self, request):
        return JsonResponse({"status": "ok"})


@method_decorator(csrf_exempt, name="dispatch")
class ETLView(View):
    """POST /api/etl/ — trigger full ETL sync."""

    def post(self, request):
        result = run_full_etl()
        return JsonResponse(result)


@method_decorator(csrf_exempt, name="dispatch")
class TrainView(View):
    """POST /api/train/ — retrain LSTM on all behavior data."""

    def post(self, request):
        data = _body(request)
        user_id = data.get("user_id")

        # Gather behavior data from Neo4j
        if user_id:
            records = graph.get_user_behavior_sequence(user_id, limit=500)
        else:
            # Global training — get all behavior
            records = graph.run_query(
                """
                MATCH (u:User)-[r:VIEWED|ADDED_TO_CART|PURCHASED]->(p:Product)
                RETURN p.id AS product_id, type(r) AS action
                LIMIT 10000
                """
            )

        model = lstm_model.train(records)
        if model:
            return JsonResponse({"status": "trained", "samples": len(records)})
        return JsonResponse({"status": "skipped", "reason": "insufficient data"})
