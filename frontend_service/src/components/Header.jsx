import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';

const Header = () => {
  const { user, logout } = useAuth();
  const { getCartItemCount } = useCart();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate('/'); };

  return (
    <header className="header">
      <div className="container">
        <Link to="/" className="logo">
          <span className="logo-icon">🛍️</span>
          <span className="logo-text">ShopMS</span>
        </Link>

        <nav className="nav">
          <Link to="/" className="nav-link">Trang chủ</Link>
          <Link to="/products" className="nav-link">Sản phẩm</Link>
          {user && <Link to="/orders" className="nav-link">Đơn hàng</Link>}
        </nav>

        <div className="header-actions">
          {user ? (
            <>
              <Link to="/cart" className="cart-btn">
                🛒
                {getCartItemCount() > 0 && (
                  <span className="cart-count">{getCartItemCount()}</span>
                )}
              </Link>
              <div className="user-dropdown">
                <div className="user-avatar">
                  {(user.first_name || user.username || 'U')[0].toUpperCase()}
                </div>
                <span className="user-name">{user.first_name || user.username}</span>
                <button onClick={handleLogout} className="logout-btn">Đăng xuất</button>
              </div>
            </>
          ) : (
            <>
              <Link to="/login" className="btn-login">Đăng nhập</Link>
              <Link to="/register" className="btn-register">Đăng ký</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
};

export default Header;
