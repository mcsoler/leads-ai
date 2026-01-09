import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Alert,
} from '@mui/material';
import { Add, People } from '@mui/icons-material';

const LeadsPage = () => {
  return (
    <Box>
      <Box sx={{ mb: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 1 }}>
            Gestión de Leads
          </Typography>
          <Typography variant="h6" color="text.secondary">
            Administra y da seguimiento a todos tus prospectos
          </Typography>
        </Box>
        <Button
          variant="contained"
          startIcon={<Add />}
          sx={{ px: 3 }}
        >
          Nuevo Lead
        </Button>
      </Box>

      <Alert severity="info" sx={{ mb: 3 }}>
        Esta página está en desarrollo. Aquí se mostrará la tabla completa de leads con filtros, búsqueda y acciones.
      </Alert>

      <Card>
        <CardContent>
          <Box sx={{ textAlign: 'center', py: 6 }}>
            <People sx={{ fontSize: 80, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h5" color="text.secondary" gutterBottom>
              Tabla de Leads
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Aquí aparecerá la tabla interactiva con todos los leads, filtros por estado, urgencia, canal, fechas, etc.
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Funcionalidades incluidas:
            </Typography>
            <Box component="ul" sx={{ textAlign: 'left', maxWidth: 400, mx: 'auto', mt: 2 }}>
              <li>Tabla con paginación</li>
              <li>Filtros avanzados</li>
              <li>Búsqueda en tiempo real</li>
              <li>Ordenamiento por columnas</li>
              <li>Acciones en lote</li>
              <li>Exportar datos</li>
              <li>Vista detallada de cada lead</li>
            </Box>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default LeadsPage;