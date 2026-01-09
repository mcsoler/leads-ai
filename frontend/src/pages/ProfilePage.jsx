import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Alert,
} from '@mui/material';
import { Person } from '@mui/icons-material';

const ProfilePage = () => {
  return (
    <Box>
      <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 1 }}>
        Mi Perfil
      </Typography>
      <Typography variant="h6" color="text.secondary" sx={{ mb: 4 }}>
        Configura tu información personal y preferencias
      </Typography>

      <Alert severity="info" sx={{ mb: 3 }}>
        Esta página está en desarrollo. Aquí podrás editar tu perfil y configuraciones.
      </Alert>

      <Card>
        <CardContent>
          <Box sx={{ textAlign: 'center', py: 6 }}>
            <Person sx={{ fontSize: 80, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h5" color="text.secondary" gutterBottom>
              Configuración de Perfil
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Aquí aparecerá la configuración de tu perfil, incluyendo:
            </Typography>
            <Box component="ul" sx={{ textAlign: 'left', maxWidth: 400, mx: 'auto', mt: 2 }}>
              <li>Información personal (nombre, email)</li>
              <li>Cambio de contraseña</li>
              <li>Configuración de notificaciones</li>
              <li>Preferencias de la aplicación</li>
              <li>Configuración de firma de email</li>
              <li>Datos de contacto adicionales</li>
              <li>Configuración de timezone</li>
            </Box>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default ProfilePage;