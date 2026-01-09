import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Alert,
} from '@mui/material';
import { Add, Group } from '@mui/icons-material';

const UsersPage = () => {
  return (
    <Box>
      <Box sx={{ mb: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 1 }}>
            Gestión de Usuarios
          </Typography>
          <Typography variant="h6" color="text.secondary">
            Administra los usuarios del sistema y sus permisos
          </Typography>
        </Box>
        <Button
          variant="contained"
          startIcon={<Add />}
          sx={{ px: 3 }}
        >
          Nuevo Usuario
        </Button>
      </Box>

      <Alert severity="info" sx={{ mb: 3 }}>
        Esta página está en desarrollo. Aquí se mostrará la gestión completa de usuarios del sistema.
      </Alert>

      <Card>
        <CardContent>
          <Box sx={{ textAlign: 'center', py: 6 }}>
            <Group sx={{ fontSize: 80, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h5" color="text.secondary" gutterBottom>
              Gestión de Usuarios
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Aquí aparecerá la gestión completa de usuarios, incluyendo:
            </Typography>
            <Box component="ul" sx={{ textAlign: 'left', maxWidth: 400, mx: 'auto', mt: 2 }}>
              <li>Lista de todos los usuarios</li>
              <li>Crear nuevos usuarios</li>
              <li>Editar perfiles y roles</li>
              <li>Activar/desactivar usuarios</li>
              <li>Cambiar contraseñas</li>
              <li>Asignar permisos específicos</li>
              <li>Historial de actividad</li>
            </Box>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default UsersPage;