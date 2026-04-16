import { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';

const CITIES = ['Hà Nội', 'TP. Hồ Chí Minh', 'Đà Nẵng', 'Hải Phòng', 'Cần Thơ', 'Biên Hòa', 'Nha Trang', 'Huế', 'Buôn Ma Thuột', 'Quy Nhơn', 'Vũng Tàu', 'Đà Lạt', 'Khác'];

const CheckoutPage = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const orderId = location.state?.orderId;

  const [form, setForm] = useState({
    full_name: [user?.first_name, user?.last_name].filter(Boolean).join(' ') || '',
    phone: user?.phone || '',
    address: '',
    city: '',
    note: '',
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  if (!orderId) {
    navigate('/cart');
    return null;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSaving(true);
    try {
      await api.createShipping({
        ...form,
        order_id: orderId,
        user_id: user.id,
      });
      navigate('/orders', { state: { success: true } });
    } catch (err) {
      setError(err.message || 'Không thể lưu thông tin giao hàng');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="checkout-page">
      <div className="container">
        <div className="checkout-wrapper">
          <div className="checkout-header">
            <div className="checkout-step done">✓ Thanh toán</div>
            <div className="checkout-step-line done" />
            <div className="checkout-step active">📦 Thông tin giao hàng</div>
            <div className="checkout-step-line" />
            <div className="checkout-step">✅ Hoàn tất</div>
          </div>

          <div className="checkout-card">
            <h2>Thông tin giao hàng</h2>
            <p className="checkout-subtitle">Đơn hàng #{orderId} đã được tạo. Vui lòng điền địa chỉ nhận hàng.</p>

            {error && <div className="error-message">{error}</div>}

            <form onSubmit={handleSubmit} className="checkout-form">
              <div className="form-row-2">
                <div className="form-group">
                  <label>Họ và tên *</label>
                  <input
                    required
                    value={form.full_name}
                    onChange={e => setForm({ ...form, full_name: e.target.value })}
                    placeholder="Nguyễn Văn A"
                  />
                </div>
                <div className="form-group">
                  <label>Số điện thoại *</label>
                  <input
                    required
                    value={form.phone}
                    onChange={e => setForm({ ...form, phone: e.target.value })}
                    placeholder="0912 345 678"
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Địa chỉ *</label>
                <input
                  required
                  value={form.address}
                  onChange={e => setForm({ ...form, address: e.target.value })}
                  placeholder="Số nhà, tên đường, phường/xã, quận/huyện"
                />
              </div>

              <div className="form-group">
                <label>Tỉnh / Thành phố *</label>
                <select required value={form.city} onChange={e => setForm({ ...form, city: e.target.value })}>
                  <option value="">-- Chọn tỉnh/thành --</option>
                  {CITIES.map(c => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>

              <div className="form-group">
                <label>Ghi chú</label>
                <textarea
                  rows={3}
                  value={form.note}
                  onChange={e => setForm({ ...form, note: e.target.value })}
                  placeholder="Ghi chú cho người giao hàng (không bắt buộc)"
                />
              </div>

              <div className="checkout-info-box">
                <span>🚚</span>
                <span>Giao hàng tiêu chuẩn — Miễn phí — Dự kiến 3-5 ngày làm việc</span>
              </div>

              <button type="submit" className="checkout-submit-btn" disabled={saving}>
                {saving ? 'Đang xử lý...' : 'Xác nhận đặt hàng'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
};

export default CheckoutPage;
