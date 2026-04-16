import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import ProductCard from '../components/ProductCard';
import Recommendations from '../components/Recommendations';
import Loading from '../components/Loading';

const HomePage = () => {
  const [featuredProducts, setFeaturedProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [productsRes, categoriesRes] = await Promise.all([
        api.getProducts('?ordering=-created_at&page_size=100'),
        api.getCategories()
      ]);
      
      setFeaturedProducts(productsRes.results?.slice(0, 8) || []);
      setCategories(categoriesRes.results || categoriesRes || []);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <Loading message="Đang tải trang chủ..." />;
  }

  return (
    <div className="home-page">
      {/* Hero Section */}
      <section className="hero">
        <div className="container">
          <div className="hero-content">
            <h1>Chào mừng đến với ECommerce</h1>
            <p>Khám phá hàng ngàn sản phẩm chất lượng với giá tốt nhất</p>
            <Link to="/products" className="cta-button">
              Mua sắm ngay
            </Link>
          </div>
        </div>
      </section>

      {/* Categories Section */}
      <section className="categories-section">
        <div className="container">
          <h2>Danh mục sản phẩm</h2>
          <div className="categories-grid">
            {categories.map(category => (
              <Link 
                key={category.id} 
                to={`/products?category=${category.slug}`}
                className="category-card"
              >
                <div className="category-image">
                  {category.image ? (
                    <img src={category.image} alt={category.name} />
                  ) : (
                    <div className="category-image-placeholder">
                      <span>{category.name.charAt(0).toUpperCase()}</span>
                    </div>
                  )}
                </div>
                <h3>{category.name}</h3>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Featured Products Section */}
      <section className="featured-products">
        <div className="container">
          <div className="section-header">
            <h2>Sản phẩm nổi bật</h2>
            <Link to="/products" className="view-all-link">
              Xem tất cả →
            </Link>
          </div>
          
          <div className="products-grid">
            {featuredProducts.map(product => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        </div>
      </section>

      {/* AI Recommendations */}
      <div className="container">
        <Recommendations title="Gợi ý cho bạn 🤖" strategy="hybrid" limit={8} />
      </div>

      {/* Features Section */}
      <section className="features">
        <div className="container">
          <div className="features-grid">
            <div className="feature">
              <div className="feature-icon">🚚</div>
              <h3>Giao hàng miễn phí</h3>
              <p>Miễn phí giao hàng cho đơn hàng trên $50</p>
            </div>
            <div className="feature">
              <div className="feature-icon">🔒</div>
              <h3>Thanh toán an toàn</h3>
              <p>Bảo mật thông tin thanh toán 100%</p>
            </div>
            <div className="feature">
              <div className="feature-icon">↩️</div>
              <h3>Đổi trả dễ dàng</h3>
              <p>Đổi trả trong vòng 30 ngày</p>
            </div>
            <div className="feature">
              <div className="feature-icon">📞</div>
              <h3>Hỗ trợ 24/7</h3>
              <p>Hỗ trợ khách hàng mọi lúc mọi nơi</p>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};

export default HomePage;