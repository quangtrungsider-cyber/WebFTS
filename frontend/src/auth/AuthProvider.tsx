import React, { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { User, AuthState } from './types';

interface AuthContextType extends AuthState {
  login: (token: string, user: User, rememberMe: boolean) => void;
  logout: () => void;
  hasPermission: (permission: string) => boolean;
  hasAnyPermission: (permissions: string[]) => boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

const TOKEN_KEY = 'webfts.auth.token';
const USER_KEY = 'webfts.auth.user';

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [state, setState] = useState<AuthState>({
    user: null,
    token: null,
    isAuthenticated: false,
    isLoading: true,
  });

  useEffect(() => {
    const initAuth = () => {
      try {
        const token = localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY);
        const userStr = localStorage.getItem(USER_KEY) || sessionStorage.getItem(USER_KEY);
        
        if (token && userStr) {
          const user = JSON.parse(userStr) as User;
          setState({
            user,
            token,
            isAuthenticated: true,
            isLoading: false,
          });
          setupFetchInterceptor(token, handleUnauthorized);
        } else {
          setState(s => ({ ...s, isLoading: false }));
        }
      } catch (e) {
        setState(s => ({ ...s, isLoading: false }));
      }
    };
    initAuth();
  }, []);

  /**
   * Token hết hạn hoặc không hợp lệ: chỉ xoá phiên, KHÔNG tự điều hướng.
   *
   * Bỏ `window.location.href = '/login?redirect=...'` (sửa 26/12) vì ba lý do,
   * cả ba đều kiểm được chứ không phải sở thích:
   *
   * 1. Ứng dụng dùng `HashRouter`, nên mọi đường dẫn thật đều nằm sau dấu
   *    thăng (`/#/login`). Gán một đường dẫn KHÔNG có dấu thăng thì trình duyệt
   *    xin `/login` từ Flask, Flask trả `index.html` qua nhánh SPA, app khởi
   *    động lại với hash RỖNG rồi nhảy về `/#/dashboard` — người dùng không bao
   *    giờ tới được trang đăng nhập bằng đường này.
   * 2. `window.location.pathname` với HashRouter luôn là đường dẫn Flask đã
   *    phục vụ, không bao giờ bằng `'/login'`, nên phép kiểm "đã ở trang đăng
   *    nhập rồi thì thôi" không bao giờ đúng.
   * 3. Nó là TẢI LẠI TOÀN TRANG, xoá sạch phiên radar đang mở.
   *
   * Không mất tính năng nào: `ProtectedRoute` đã chuyển hướng bằng
   * `<Navigate to="/login" state={{ from: location }} />`, và `LoginPage` đọc
   * đường quay lại từ `location.state.from` — nó CHƯA BAO GIỜ đọc `?redirect=`.
   */
  const handleUnauthorized = () => {
    logout();
  };

  const login = (token: string, user: User, rememberMe: boolean) => {
    if (rememberMe) {
      localStorage.setItem(TOKEN_KEY, token);
      localStorage.setItem(USER_KEY, JSON.stringify(user));
    } else {
      sessionStorage.setItem(TOKEN_KEY, token);
      sessionStorage.setItem(USER_KEY, JSON.stringify(user));
    }
    
    setState({
      user,
      token,
      isAuthenticated: true,
      isLoading: false,
    });
    
    setupFetchInterceptor(token, handleUnauthorized);
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    sessionStorage.removeItem(TOKEN_KEY);
    sessionStorage.removeItem(USER_KEY);
    
    setState({
      user: null,
      token: null,
      isAuthenticated: false,
      isLoading: false,
    });
    
    // Clear fetch interceptor
    setupFetchInterceptor(null, handleUnauthorized);
  };

  const hasPermission = (permission: string): boolean => {
    if (!state.user || !state.user.permissions) return false;
    if (state.user.permissions.includes('*')) return true;
    if (state.user.permissions.includes(permission)) return true;
    
    const parts = permission.split('.');
    if (parts.length > 1) {
      const wildcard = `${parts[0]}.*`;
      if (state.user.permissions.includes(wildcard)) return true;
    }
    return false;
  };

  const hasAnyPermission = (permissions: string[]): boolean => {
    return permissions.some(hasPermission);
  };

  return (
    <AuthContext.Provider value={{ ...state, login, logout, hasPermission, hasAnyPermission }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

// Setup global fetch interceptor
const originalFetch = window.fetch;
let currentToken: string | null = null;
let onUnauthorizedCb: (() => void) | null = null;

const setupFetchInterceptor = (token: string | null, onUnauthorized: () => void) => {
  currentToken = token;
  onUnauthorizedCb = onUnauthorized;
};

window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  const isApi = typeof input === 'string' && input.startsWith('/api');
  
  if (isApi && currentToken) {
    init = init || {};
    init.headers = {
      ...init.headers,
      'Authorization': `Bearer ${currentToken}`
    };
  }
  
  const response = await originalFetch(input, init);

  // 401 và 403 là HAI chuyện khác nhau, và máy chủ cố ý phân biệt rõ:
  // `auth_manager.require_permission` trả 401 khi KHÔNG có/sai token, và chỉ
  // trả 403 khi token HỢP LỆ nhưng vai không đủ quyền.
  //
  //   401 -> phiên hỏng  -> xoá phiên, `ProtectedRoute` tự đưa về /#/login.
  //   403 -> phiên vẫn tốt -> KHÔNG đụng gì, trả nguyên phản hồi cho nơi gọi.
  //
  // Trước 26/12, nhánh 403 gán `window.location.href = '/unauthorized'`. Hai
  // cái sai: (a) app dùng HashRouter nên đường dẫn không có dấu thăng chẳng bao
  // giờ tới được `/#/unauthorized` — nó rơi vào nhánh SPA của Flask rồi nhảy về
  // dashboard; (b) đó là TẢI LẠI TOÀN TRANG, nên chỉ cần một lượt dò nền bị 403
  // là mất sạch phiên radar đang mở. Vòng dò `/api/server/status` chạy 10 giây
  // một lần, nên "chỉ một lượt" không phải giả thiết xa vời.
  //
  // Phân quyền theo TRANG vẫn do `ProtectedRoute` lo, không phải việc của bộ
  // chặn fetch — gộp hai thứ vào đây là lý do nhánh 403 thành ra phá hoại.
  if (isApi && response.status === 401 && onUnauthorizedCb) {
    onUnauthorizedCb();
  }

  return response;
};
