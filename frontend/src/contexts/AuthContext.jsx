import React, { createContext, useState, useContext, useEffect } from 'react';
import { apiService } from '../services/apiService';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [token, setToken] = useState(localStorage.getItem('token'));

  // Definir logout primero
  const logout = () => {
    console.log('[AuthContext] Logout ejecutado');
    setUser(null);
    setToken(null);
    localStorage.removeItem('token');
    apiService.removeAuthToken();
  };

  // Configurar token en apiService cuando cambie
  useEffect(() => {
    console.log('[AuthContext] Token changed:', token ? 'Token exists' : 'No token');
    if (token) {
      apiService.setAuthToken(token);
    } else {
      apiService.removeAuthToken();
    }
  }, [token]);

  // Verificar token al cargar la aplicación (SOLO UNA VEZ)
  useEffect(() => {
    const initAuth = async () => {
      const storedToken = localStorage.getItem('token');
      console.log('[AuthContext] Init - Token en localStorage:', storedToken ? 'Existe' : 'No existe');
      
      if (storedToken && !user) {
        console.log('[AuthContext] Verificando token...');
        try {
          const response = await apiService.get('/users/profile');
          console.log('[AuthContext] Respuesta del perfil:', response.data);
          if (response.data.user) {
            setUser(response.data.user);
            setToken(storedToken);
            console.log('[AuthContext] Usuario cargado:', response.data.user);
          } else {
            console.log('[AuthContext] Respuesta sin usuario, haciendo logout');
            logout();
          }
        } catch (error) {
          console.error('[AuthContext] Error verifying token:', error);
          console.error('[AuthContext] Error details:', error.response?.data);
          console.log('[AuthContext] Error al verificar token, haciendo logout');
          logout();
        }
      } else if (!storedToken) {
        console.log('[AuthContext] No hay token guardado');
      }
      setLoading(false);
    };

    initAuth();
  }, []); // Solo ejecutar una vez al montar

  const login = async (email, password) => {
    try {
      console.log('[AuthContext] Intentando login...');
      const response = await apiService.post('/users/login', {
        email,
        password
      });

      console.log('[AuthContext] Respuesta del login:', response.data);

      if (response.data.access_token && response.data.user) {
        const { access_token, user } = response.data;
        
        console.log('[AuthContext] Token recibido, guardando...');
        
        // Guardar token
        setToken(access_token);
        localStorage.setItem('token', access_token);
        
        // Guardar usuario
        setUser(user);
        
        console.log('[AuthContext] Login exitoso, usuario:', user);
        return { success: true, user };
      } else {
        console.log('[AuthContext] Respuesta inválida del servidor');
        return { 
          success: false, 
          error: 'Invalid response from server' 
        };
      }
    } catch (error) {
      console.error('[AuthContext] Login error:', error);
      
      const errorMessage = error.response?.data?.error || 
                          error.message || 
                          'Error de conexión';
      
      return { 
        success: false, 
        error: errorMessage 
      };
    }
  };

  const register = async (userData) => {
    try {
      const response = await apiService.post('/users/register', userData);

      if (response.data.access_token && response.data.user) {
        const { access_token, user } = response.data;
        
        // Guardar token
        setToken(access_token);
        localStorage.setItem('token', access_token);
        
        // Guardar usuario
        setUser(user);
        
        return { success: true, user };
      } else {
        return { 
          success: false, 
          error: 'Invalid response from server' 
        };
      }
    } catch (error) {
      console.error('Register error:', error);
      
      const errorMessage = error.response?.data?.error || 
                          error.message || 
                          'Error de conexión';
      
      return { 
        success: false, 
        error: errorMessage 
      };
    }
  };

  const updateProfile = async (profileData) => {
    try {
      const response = await apiService.put('/users/profile', profileData);
      
      if (response.data.user) {
        setUser(response.data.user);
        return { success: true, user: response.data.user };
      }
      
      return { success: false, error: 'Failed to update profile' };
    } catch (error) {
      console.error('Update profile error:', error);
      
      const errorMessage = error.response?.data?.error || 
                          error.message || 
                          'Error al actualizar perfil';
      
      return { success: false, error: errorMessage };
    }
  };

  const changePassword = async (currentPassword, newPassword) => {
    try {
      const response = await apiService.put('/users/change-password', {
        current_password: currentPassword,
        new_password: newPassword
      });
      
      return { success: true, message: response.data.message };
    } catch (error) {
      console.error('Change password error:', error);
      
      const errorMessage = error.response?.data?.error || 
                          error.message || 
                          'Error al cambiar contraseña';
      
      return { success: false, error: errorMessage };
    }
  };

  const refreshUserProfile = async () => {
    try {
      if (!token) return;
      
      const response = await apiService.get('/users/profile');
      if (response.data.user) {
        setUser(response.data.user);
      }
    } catch (error) {
      console.error('Error refreshing user profile:', error);
    }
  };

  // Verificar si el usuario tiene un rol específico
  const hasRole = (role) => {
    return user?.role === role;
  };

  // Verificar si el usuario es admin
  const isAdmin = () => {
    return user?.role === 'admin';
  };

  // Verificar si el usuario puede realizar una acción
  const canPerformAction = (action) => {
    if (!user) return false;
    
    const userRole = user.role;
    
    const permissions = {
      admin: ['all'],
      agent: ['view_leads', 'edit_leads', 'view_dashboard', 'view_profile'],
      viewer: ['view_leads', 'view_dashboard', 'view_profile']
    };
    
    const userPermissions = permissions[userRole] || [];
    
    return userPermissions.includes('all') || userPermissions.includes(action);
  };

  const value = {
    // Estado
    user,
    loading,
    token,
    isAuthenticated: !!user,
    
    // Acciones
    login,
    register,
    logout,
    updateProfile,
    changePassword,
    refreshUserProfile,
    
    // Utilidades
    hasRole,
    isAdmin,
    canPerformAction,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};