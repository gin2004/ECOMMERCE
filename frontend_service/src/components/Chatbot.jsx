import { useState, useRef, useEffect } from 'react';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';

const QUICK_REPLIES = [
  { label: '📱 Điện thoại hot nhất', text: 'điện thoại bán chạy nhất hiện nay' },
  { label: '💻 Laptop tốt nhất', text: 'gợi ý laptop tốt nhất' },
  { label: '📚 Sách hay nhất', text: 'gợi ý sách hay nhất' },
  { label: '👟 Giày thể thao', text: 'giày sneaker đẹp' },
  { label: '💰 Sản phẩm giá rẻ', text: 'sản phẩm giá rẻ tốt nhất' },
  { label: '🔥 Đang hot', text: 'sản phẩm đang phổ biến nhất' },
  { label: '🎮 Đồ chơi LEGO', text: 'đồ chơi lego' },
  { label: '🏋️ Dụng cụ thể thao', text: 'dụng cụ thể thao tốt' },
];

// Format chatbot message with better readability
function formatMessage(text) {
  if (!text) return null;
  
  // Split by double newlines for paragraphs
  const paragraphs = text.split('\n\n');
  
  return paragraphs.map((para, idx) => {
    // Check if it's a product list item (starts with "- ")
    if (para.trim().startsWith('- ')) {
      const lines = para.split('\n');
      const productName = lines[0].replace(/^-\s*/, '');
      const details = lines.slice(1);
      
      return (
        <div key={idx} className="chatbot-product-item">
          <div className="chatbot-product-name">{productName}</div>
          {details.map((detail, i) => {
            const cleaned = detail.trim();
            if (!cleaned) return null;
            return (
              <div key={i} className="chatbot-product-detail">
                {cleaned}
              </div>
            );
          })}
        </div>
      );
    }
    
    // Regular paragraph
    return (
      <p key={idx} className="chatbot-paragraph">
        {para.trim()}
      </p>
    );
  });
}

export default function Chatbot() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Xin chào! Tôi có thể giúp bạn tìm sản phẩm phù hợp. Chọn gợi ý bên dưới hoặc nhập câu hỏi nhé 👇',
      showQuickReplies: true,
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async (text) => {
    const trimmed = text.trim();
    if (!trimmed || loading) return;

    setMessages(prev => [...prev, { role: 'user', content: trimmed }]);
    setInput('');
    setLoading(true);

    try {
      const history = messages.slice(-6).map(m => ({ role: m.role, content: m.content }));
      const res = await api.chat(trimmed, user?.id, history);
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: res.answer, products: res.products, showQuickReplies: true }
      ]);
    } catch {
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: 'Xin lỗi, có lỗi xảy ra. Vui lòng thử lại.', showQuickReplies: true }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(input); }
  };

  // Only show quick replies on the last assistant message
  const lastAssistantIdx = messages.map((m, i) => m.role === 'assistant' ? i : -1).filter(i => i >= 0).pop();

  return (
    <div className="chatbot-container">
      {open && (
        <div className="chatbot-window" role="dialog" aria-label="AI Shopping Assistant">
          <div className="chatbot-header">
            <span>🤖 AI Assistant</span>
            <button onClick={() => setOpen(false)} aria-label="Close chat">✕</button>
          </div>

          <div className="chatbot-messages">
            {messages.map((msg, i) => (
              <div key={i}>
                <div className={`chatbot-msg chatbot-msg--${msg.role}`}>
                  <div className="chatbot-msg-content">
                    {msg.role === 'assistant' ? formatMessage(msg.content) : <p>{msg.content}</p>}
                  </div>
                  
                  {msg.products?.length > 0 && (
                    <div className="chatbot-products-grid">
                      {msg.products.slice(0, 3).map(p => (
                        <a key={p.id} href={`/products/${p.id}`} className="chatbot-product-card">
                          <div className="chatbot-product-card-name">{p.name}</div>
                          <div className="chatbot-product-card-price">${p.price}</div>
                          {p.stock > 0 ? (
                            <div className="chatbot-product-card-stock">Còn hàng: {p.stock}</div>
                          ) : (
                            <div className="chatbot-product-card-stock out">Hết hàng</div>
                          )}
                        </a>
                      ))}
                    </div>
                  )}
                </div>

                {/* Quick replies only on last assistant message */}
                {msg.role === 'assistant' && msg.showQuickReplies && i === lastAssistantIdx && !loading && (
                  <div className="chatbot-quick-replies">
                    {QUICK_REPLIES.map((qr) => (
                      <button
                        key={qr.text}
                        className="chatbot-quick-reply-btn"
                        onClick={() => sendMessage(qr.text)}
                      >
                        {qr.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}

            {loading && (
              <div className="chatbot-msg chatbot-msg--assistant">
                <span className="chatbot-typing">●●●</span>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="chatbot-input">
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="Hỏi về sản phẩm..."
              disabled={loading}
              aria-label="Chat input"
            />
            <button onClick={() => sendMessage(input)} disabled={loading || !input.trim()} aria-label="Send">
              ➤
            </button>
          </div>
        </div>
      )}
      <button
        className="chatbot-toggle"
        onClick={() => setOpen(o => !o)}
        aria-label="Toggle AI chat assistant"
      >
        {open ? '✕' : '💬'}
      </button>
    </div>
  );
}
