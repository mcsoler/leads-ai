import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Box,
  Chip,
  Divider,
  useTheme,
} from '@mui/material';
import {
  Dashboard,
  People,
  Person,
  Settings,
  SmartToy,
  Analytics,
  Group,
  WhatsApp,
} from '@mui/icons-material';

import { useAuth } from '../../contexts/AuthContext';

export const Sidebar = ({ drawerWidth, mobileOpen, onDrawerToggle, isMobile }) => {
  const theme = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const { user, isAdmin } = useAuth();

  // Configuración de los elementos del menú
  const menuItems = [
    {
      text: 'Dashboard',
      icon: <Dashboard />,
      path: '/dashboard',
      description: 'Panel principal',
      roles: ['admin', 'agent', 'viewer'],
    },
    {
      text: 'Leads',
      icon: <People />,
      path: '/leads',
      description: 'Gestión de prospectos',
      roles: ['admin', 'agent', 'viewer'],
      badge: 'NEW',
    },
    {
      text: 'Usuarios',
      icon: <Group />,
      path: '/users',
      description: 'Administrar usuarios',
      roles: ['admin'],
    },
    {
      text: 'Configuración IA',
      icon: <SmartToy />,
      path: '/ai-config',
      description: 'Configurar inteligencia artificial',
      roles: ['admin'],
    },
    {
      text: 'WhatsApp Business',
      icon: <WhatsApp />,
      path: '/whatsapp-config',
      description: 'Configurar WhatsApp API',
      roles: ['admin'],
    },
    {
      text: 'Mi Perfil',
      icon: <Person />,
      path: '/profile',
      description: 'Configurar mi cuenta',
      roles: ['admin', 'agent', 'viewer'],
    },
  ];

  // Filtrar elementos del menú según el rol del usuario
  const filteredMenuItems = menuItems.filter(item => 
    item.roles.includes(user?.role)
  );

  const handleNavigation = (path) => {
    navigate(path);
    if (isMobile) {
      onDrawerToggle();
    }
  };

  const isActive = (path) => {
    return location.pathname === path;
  };

  const drawerContent = (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header del sidebar */}
      <Box
        sx={{
          p: 3,
          background: 'linear-gradient(135deg, #1976d2 0%, #1565c0 100%)',
          color: 'white',
        }}
      >
        <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>
          Leads AI
        </Typography>
        <Typography variant="body2" sx={{ opacity: 0.9 }}>
          Sistema de Gestión Inteligente
        </Typography>
      </Box>

      {/* Información del usuario */}
      <Box sx={{ p: 2, bgcolor: 'background.default', borderBottom: '1px solid', borderColor: 'divider' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box
            sx={{
              width: 40,
              height: 40,
              borderRadius: '50%',
              bgcolor: 'primary.main',
              color: 'white',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontSize: '1.1rem',
              fontWeight: 600,
            }}
          >
            {user?.first_name?.charAt(0)}{user?.last_name?.charAt(0)}
          </Box>
          <Box sx={{ flex: 1, minWidth: 0 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600, lineHeight: 1.2 }} noWrap>
              {user?.first_name} {user?.last_name}
            </Typography>
            <Chip
              label={user?.role}
              size="small"
              color={user?.role === 'admin' ? 'error' : 'primary'}
              sx={{
                mt: 0.5,
                height: 20,
                fontSize: '0.7rem',
                textTransform: 'uppercase',
                letterSpacing: 0.5,
              }}
            />
          </Box>
        </Box>
      </Box>

      {/* Lista de navegación */}
      <Box sx={{ flex: 1, overflow: 'auto' }}>
        <List sx={{ py: 1 }}>
          {filteredMenuItems.map((item, index) => (
            <ListItem key={item.text} disablePadding>
              <ListItemButton
                onClick={() => handleNavigation(item.path)}
                sx={{
                  mx: 1,
                  mb: 0.5,
                  borderRadius: 2,
                  minHeight: 48,
                  backgroundColor: isActive(item.path) ? 'primary.main' : 'transparent',
                  color: isActive(item.path) ? 'white' : 'text.primary',
                  '&:hover': {
                    backgroundColor: isActive(item.path) 
                      ? 'primary.dark' 
                      : 'action.hover',
                  },
                  transition: theme.transitions.create(['background-color'], {
                    duration: theme.transitions.duration.short,
                  }),
                }}
              >
                <ListItemIcon
                  sx={{
                    minWidth: 40,
                    color: isActive(item.path) ? 'white' : 'text.secondary',
                  }}
                >
                  {item.icon}
                </ListItemIcon>
                
                <ListItemText
                  primary={item.text}
                  secondary={!isActive(item.path) ? item.description : null}
                  primaryTypographyProps={{
                    fontSize: '0.95rem',
                    fontWeight: isActive(item.path) ? 600 : 500,
                  }}
                  secondaryTypographyProps={{
                    fontSize: '0.75rem',
                    color: 'text.secondary',
                  }}
                />
                
                {item.badge && (
                  <Chip
                    label={item.badge}
                    size="small"
                    color="secondary"
                    sx={{
                      height: 20,
                      fontSize: '0.7rem',
                      fontWeight: 600,
                    }}
                  />
                )}
              </ListItemButton>
            </ListItem>
          ))}
        </List>
      </Box>

      {/* Footer del sidebar */}
      <Box sx={{ p: 2, borderTop: '1px solid', borderColor: 'divider' }}>
        <Box sx={{ textAlign: 'center' }}>
          <Typography variant="caption" color="text.secondary" sx={{ fontSize: '0.7rem' }}>
            Leads AI v1.0
          </Typography>
          <br />
          <Typography variant="caption" color="text.secondary" sx={{ fontSize: '0.7rem' }}>
            Sistema de Gestión Inteligente
          </Typography>
        </Box>
      </Box>
    </Box>
  );

  return (
    <Box
      component="nav"
      sx={{
        width: { lg: drawerWidth },
        flexShrink: { lg: 0 },
      }}
    >
      {/* Drawer móvil */}
      {isMobile && (
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={onDrawerToggle}
          ModalProps={{
            keepMounted: true, // Mejor performance en móviles
          }}
          sx={{
            display: { xs: 'block', lg: 'none' },
            '& .MuiDrawer-paper': {
              boxSizing: 'border-box',
              width: drawerWidth,
              borderRight: 'none',
              boxShadow: theme.shadows[8],
            },
          }}
        >
          {drawerContent}
        </Drawer>
      )}

      {/* Drawer desktop */}
      {!isMobile && (
        <Drawer
          variant="permanent"
          sx={{
            display: { xs: 'none', lg: 'block' },
            '& .MuiDrawer-paper': {
              boxSizing: 'border-box',
              width: drawerWidth,
              borderRight: 'none',
              boxShadow: '2px 0 8px rgba(0,0,0,0.1)',
              zIndex: theme.zIndex.drawer,
            },
          }}
          open
        >
          {drawerContent}
        </Drawer>
      )}
    </Box>
  );
};