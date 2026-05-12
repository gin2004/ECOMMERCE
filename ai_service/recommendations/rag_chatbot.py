"""
RAG Chatbot — rule-based fallback khi không có OpenAI key.
Trả lời tiếng Việt, dựa trên sản phẩm lấy từ Neo4j + product_service.
"""

import logging
import re
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from django.conf import settings
from django.core.cache import cache
from . import graph

logger = logging.getLogger(__name__)

# Connection pooling for better performance
_session = requests.Session()
_session.headers.update({"Connection": "keep-alive"})
adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=20)
_session.mount("http://", adapter)
_session.mount("https://", adapter)

# ── Constants ─────────────────────────────────────────────────────────────────

CACHE_TIMEOUT = 300  # 5 minutes
MAX_WORKERS = 5  # Concurrent requests

VI_TO_EN_MAP = {
    "sách": "book", "sach": "book",
    "điện thoại": "phone", "dien thoai": "phone",
    "laptop": "laptop", "máy tính": "laptop", "may tinh": "laptop",
    "tai nghe": "headphone", "headphone": "headphone",
    "tivi": "tv", "ti vi": "tv", "màn hình": "tv",
    "đồng hồ": "watch", "dong ho": "watch",
    "giày": "sneaker", "giay": "sneaker", "sneaker": "sneaker",
    "quần": "jeans", "quan": "jeans", "áo": "shirt", "ao": "shirt",
    "váy": "dress", "vay": "dress",
    "xe đạp": "bicycle", "xe dap": "bicycle",
    "thể thao": "sport", "the thao": "sport",
    "đồ chơi": "lego", "do choi": "lego", "lego": "lego",
    "thú cưng": "pet", "thu cung": "pet", "chó": "dog", "cho": "dog",
    "mèo": "cat", "meo": "cat",
    "ô tô": "car", "xe hoi": "car", "lốp": "tire",
    "mỹ phẩm": "loreal", "my pham": "loreal", "son": "makeup",
    "thực phẩm": "nestle", "thuc pham": "nestle", "đồ ăn": "nestle",
    "camera": "camera", "máy ảnh": "camera", "may anh": "camera",
    "máy tính bảng": "ipad", "may tinh bang": "ipad", "ipad": "ipad",
    "samsung": "samsung", "apple": "apple", "iphone": "iphone",
    "nike": "nike", "adidas": "adidas",
}

STOP_WORDS = {
    "gợi", "ý", "goi", "cho", "tôi", "toi", "tốt", "nhất", "tot", "nhat",
    "tư", "vấn", "van", "mua", "cần", "can", "muốn", "muon",
    "recommend", "suggest", "best", "good", "tìm", "tim",
    "có", "co", "nào", "nao", "loại", "loai", "sản", "phẩm", "san", "pham",
    "giá", "rẻ", "gia", "re", "đắt", "dat", "bạn", "ban", "ơi", "oi",
    "nhé", "nhe", "nên", "nen", "hãy", "hay", "được", "duoc", "với", "voi",
    "một", "mot", "các", "cac", "những", "nhung", "và", "va", "là", "la",
    "bán", "ban", "chạy", "chay", "hiện", "hien", "tại", "tai",
    "hay", "nhất", "nhat", "mới", "moi", "phổ", "pho", "biến", "bien",
}

# ── Fetch helpers ─────────────────────────────────────────────────────────────

def _fetch_single_product(pid):
    """Fetch a single product with caching."""
    cache_key = f"product_{pid}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    try:
        r = _session.get(
            f"{settings.PRODUCT_SERVICE_URL}/api/products/{pid}/",
            timeout=3
        )
        if r.status_code == 200:
            product = r.json()
            cache.set(cache_key, product, CACHE_TIMEOUT)
            return product
    except Exception as e:
        logger.warning(f"Failed to fetch product {pid}: {e}")
    return None


def _fetch_products(product_ids):
    """Fetch multiple products concurrently."""
    if not product_ids:
        return []
    
    products = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(_fetch_single_product, pid): pid 
                   for pid in product_ids[:8]}
        for future in as_completed(futures):
            result = future.result()
            if result:
                products.append(result)
    
    return products


def _fetch_trending_products(limit=6):
    """Fetch trending products with caching."""
    cache_key = f"trending_products_{limit}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    try:
        r = _session.get(
            f"{settings.PRODUCT_SERVICE_URL}/api/products/?page_size={limit}&ordering=-created_at",
            timeout=3,
        )
        if r.status_code == 200:
            data = r.json()
            results = data.get("results", data) if isinstance(data, dict) else data
            cache.set(cache_key, results, CACHE_TIMEOUT)
            return results
    except Exception as e:
        logger.warning(f"Failed to fetch trending products: {e}")
    return []


@lru_cache(maxsize=128)
def _extract_keyword(query):
    """Trích từ khóa sản phẩm, map tiếng Việt → tiếng Anh nếu cần."""
    q = query.lower()

    # Thử match cụm từ trước (longest match first)
    for vi, en in sorted(VI_TO_EN_MAP.items(), key=lambda x: len(x[0]), reverse=True):
        if vi in q:
            return en

    words = q.split()
    keywords = [w for w in words if w not in STOP_WORDS and len(w) > 2]
    if keywords:
        keywords.sort(key=len, reverse=True)
        return keywords[0]
    return query[:20]


def _search_products_by_keyword(keyword, limit=6):
    """Search products by keyword with caching."""
    cache_key = f"search_{keyword}_{limit}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    try:
        r = _session.get(
            f"{settings.PRODUCT_SERVICE_URL}/api/products/?search={keyword}&page_size={limit}",
            timeout=3,
        )
        if r.status_code == 200:
            data = r.json()
            results = data.get("results", data) if isinstance(data, dict) else data
            cache.set(cache_key, results, CACHE_TIMEOUT)
            return results
    except Exception as e:
        logger.warning(f"Failed to search products by keyword '{keyword}': {e}")
    return []


def _contains_phrase(text, phrases):
    """Check if text contains any of the phrases."""
    normalized = f" {text.lower()} "
    for phrase in phrases:
        candidate = phrase.lower().strip()
        if " " in candidate:
            if candidate in text.lower():
                return True
        elif f" {candidate} " in normalized:
            return True
    return False


def _text_blob(product):
    """Extract searchable text from product."""
    category = product.get("category_detail") or {}
    brand = product.get("brand_detail") or {}
    product_type = product.get("product_type_detail") or {}
    parts = [
        product.get("name", ""),
        product.get("description", ""),
        category.get("name", "") if isinstance(category, dict) else "",
        brand.get("name", "") if isinstance(brand, dict) else "",
        product_type.get("name", "") if isinstance(product_type, dict) else "",
    ]
    return " ".join(str(part).lower() for part in parts if part)


@lru_cache(maxsize=64)
def _detect_query_profile(query):
    """Detect query intent and return matching profile."""
    q = query.lower()
    
    profiles = [
        {
            "label": "sach",
            "tokens": ["sach", "sách", "book", "tieu thuyet", "truyen", "truyện"],
            "must_match": ["book", "books"],
            "prefer": ["book", "books", "author", "penguin", "clean code", "pragmatic", "atomic habits"],
        },
        {
            "label": "laptop",
            "tokens": ["laptop", "macbook", "notebook"],
            "must_match": ["laptop"],
            "prefer": ["laptop", "notebook", "macbook"],
        },
        {
            "label": "dien thoai",
            "tokens": ["dien thoai", "điện thoại", "phone", "iphone", "smartphone"],
            "must_match": ["phone", "smartphone", "iphone"],
            "prefer": ["phone", "smartphone", "iphone", "samsung", "apple"],
        },
        {
            "label": "tv",
            "tokens": ["tivi", "ti vi", "tv", "television"],
            "must_match": ["tv", "television"],
            "prefer": ["tv", "television", "qled", "oled", "smart tv"],
        },
    ]
    
    for profile in profiles:
        if any(token in q for token in profile["tokens"]):
            return {
                "label": profile["label"],
                "must_match": profile["must_match"],
                "prefer": profile["prefer"],
            }
    
    return {
        "label": "san pham",
        "must_match": [],
        "prefer": [],
    }


def _rank_products_for_query(products, query):
    """Rank products based on query relevance."""
    if not products:
        return []
    
    profile = _detect_query_profile(query)
    q_lower = query.lower()
    query_words = [word for word in re.split(r"\W+", q_lower) if len(word) > 2]
    
    scored = []
    for product in products:
        blob = _text_blob(product)
        score = 0

        # Prefer tokens
        score += sum(3 for token in profile["prefer"] if token in blob)

        # Must match tokens
        if profile["must_match"]:
            if any(token in blob for token in profile["must_match"]):
                score += 8
            else:
                continue  # Skip if must_match not satisfied

        # Exact query in name
        name = str(product.get("name", "")).lower()
        if q_lower in name:
            score += 5

        # Query words in blob
        score += sum(1 for word in query_words if word in blob)

        scored.append((score, product))

    # Sort by score, stock, and price
    scored.sort(
        key=lambda item: (
            item[0],
            float(item[1].get("stock", 0) or 0),
            -float(item[1].get("price", 0) or 0),
        ),
        reverse=True,
    )
    return [product for score, product in scored if score > 0]


# ── Formatting ────────────────────────────────────────────────────────────────

def _product_summary(p):
    """Format product as summary text."""
    cat = p.get("category_detail") or {}
    cat_name = cat.get("name", "") if isinstance(cat, dict) else ""
    brand = p.get("brand_detail") or {}
    brand_name = brand.get("name", "") if isinstance(brand, dict) else ""
    description = re.sub(r"\s+", " ", str(p.get("description", "")).strip())
    short_description = description[:90].rstrip()
    return "\n".join(
        [
            f"- {p.get('name')}",
            f"  Thuong hieu: {brand_name or 'Dang cap nhat'}",
            f"  Gia: ${p.get('price')}",
            f"  Danh muc: {cat_name or 'Khac'} | Con hang: {p.get('stock')}",
            f"  Mo ta: {short_description or 'Chua co mo ta.'}",
        ]
    )


def _build_context(products):
    """Build context string from products."""
    return "\n".join(_product_summary(p) for p in products)


# ── Rule-based Vietnamese response ────────────────────────────────────────────

def _rule_based_answer(query, products):
    """Generate rule-based answer in Vietnamese."""
    q = query.lower()
    product_list = "\n\n".join(_product_summary(p) for p in products[:5]) if products else ""
    profile = _detect_query_profile(query)

    if not products:
        if profile["label"] == "sach":
            return "Toi chua tim thay sach phu hop. Ban thu tim voi tu khoa cu the hon, vi du: sach lap trinh, sach kinh doanh."
        return "Toi chua tim thay san pham phu hop. Ban thu mo ta cu the hon nhu muc gia, thuong hieu hoac danh muc."

    # Greeting
    if _contains_phrase(q, ["xin chào", "hello", "hi", "chào", "alo", "hey"]):
        return f"Xin chào! Tôi là trợ lý mua sắm AI 🤖\nTôi có thể giúp bạn tìm sản phẩm, so sánh giá, hoặc gợi ý phù hợp với nhu cầu.\n\nMột số sản phẩm nổi bật:\n{product_list}"

    # Non-product queries
    if _contains_phrase(q, ["đơn hàng", "order", "tài khoản", "account", "giao hàng", "shipping", "vận chuyển"]):
        return "Tôi chỉ hỗ trợ tìm kiếm và tư vấn sản phẩm. Để xem đơn hàng, bạn vui lòng vào mục 'Đơn hàng' trên menu nhé! 😊"

    # Price-based queries
    if any(w in q for w in ["rẻ", "giá rẻ", "cheap", "affordable", "budget", "tiết kiệm", "ít tiền"]):
        cheap = sorted(products, key=lambda p: float(p.get("price", 0)))
        return "Cac lua chon gia tot nhat:\n\n" + "\n\n".join(_product_summary(p) for p in cheap[:5])

    if any(w in q for w in ["đắt", "cao cấp", "premium", "luxury", "xịn", "chất lượng cao"]):
        expensive = sorted(products, key=lambda p: float(p.get("price", 0)), reverse=True)
        return "Cac lua chon cao cap:\n\n" + "\n\n".join(_product_summary(p) for p in expensive[:5])

    # Recommendation queries
    if any(w in q for w in ["gợi ý", "recommend", "suggest", "nên mua", "tốt nhất", "best", "tư vấn"]):
        if profile["label"] == "sach":
            return f"Neu ban dang tim sach hay, day la cac tua phu hop nhat toi loc duoc:\n\n{product_list}"
        return f"Day la cac san pham phu hop nhat voi nhu cau cua ban:\n\n{product_list}"

    # Trending queries
    if any(w in q for w in ["phổ biến", "trending", "hot", "bán chạy", "nổi bật", "popular"]):
        if profile["label"] == "sach":
            return f"Cac cuon sach dang noi bat trong kho hien tai:\n\n{product_list}"
        return f"Cac san pham dang duoc quan tam nhieu:\n\n{product_list}"

    # Default response
    if profile["label"] == "sach":
        return f"Toi tim thay cac cuon sach sau:\n\n{product_list}"
    return f"Toi tim thay cac san pham sau:\n\n{product_list}"


# ── LLM call ──────────────────────────────────────────────────────────────────

def _call_llm(system_prompt, user_message):
    """Call OpenAI LLM with error handling."""
    if not settings.OPENAI_API_KEY:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            max_tokens=512,
            temperature=0.7,
        )
        return response.choices[0].message.content
    except Exception as e:
        logger.error(f"OpenAI error: {e}")
        return None


# ── Main entry ────────────────────────────────────────────────────────────────

def chat(user_message, user_id=None, conversation_history=None):
    """
    Main chatbot entry point.
    Returns {answer, products, sources}
    """
    
    # 1. Gather recommendations from Neo4j graph
    graph_recs = []
    try:
        if user_id:
            graph_recs += graph.get_collaborative_recommendations(user_id, limit=5)
            graph_recs += graph.get_content_based_recommendations(user_id, limit=5)
        if not graph_recs:
            graph_recs = graph.get_trending_products(limit=8)
        search_recs = graph.search_products_by_query(user_message, limit=5)
        graph_recs = search_recs + graph_recs
    except Exception as e:
        logger.warning(f"Neo4j graph query failed: {e}")
        graph_recs = []

    # Deduplicate graph recommendations
    seen, unique_recs = set(), []
    for r in graph_recs:
        pid = r.get("product_id")
        if pid and pid not in seen:
            seen.add(pid)
            unique_recs.append(r)

    # 2. Fetch products concurrently
    products = _fetch_products([r["product_id"] for r in unique_recs[:8]])

    # 3. Keyword search to supplement results
    keyword = _extract_keyword(user_message)
    if len(keyword) > 2:
        keyword_products = _search_products_by_keyword(keyword, limit=6)
        existing_ids = {p["id"] for p in products}
        relevant = [p for p in keyword_products if p["id"] not in existing_ids]
        products = relevant + products

    # 4. Rank products by relevance
    ranked_products = _rank_products_for_query(products, user_message)
    if ranked_products:
        products = ranked_products

    products = products[:8]

    # 5. Trending fallback if no products found
    if not products:
        products = _fetch_trending_products(limit=6)
        ranked_products = _rank_products_for_query(products, user_message)
        if ranked_products:
            products = ranked_products

    # 6. Generate answer (LLM or rule-based)
    llm_answer = None
    if settings.OPENAI_API_KEY:
        context = _build_context(products)
        system_prompt = f"""Bạn là trợ lý mua sắm AI cho một cửa hàng thương mại điện tử.
Hãy trả lời bằng tiếng Việt, thân thiện và ngắn gọn (dưới 200 từ).
Nếu được hỏi về sản phẩm, hãy đề cập tên và giá cụ thể.
Nếu được hỏi về đơn hàng hoặc tài khoản, hãy nói bạn chỉ hỗ trợ tìm kiếm sản phẩm.

Sản phẩm hiện có:
{context if context else "Chưa có sản phẩm cụ thể."}"""
        llm_answer = _call_llm(system_prompt, user_message)

    answer = llm_answer if llm_answer else _rule_based_answer(user_message, products)

    return {
        "answer": answer,
        "products": products[:5],
        "sources": [r.get("product_id") for r in unique_recs[:5]],
    }
