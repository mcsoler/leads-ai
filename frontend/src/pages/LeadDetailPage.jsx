import React from 'react';
import { useParams } from 'react-router-dom';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Alert,
} from '@mui/material';
import { Person } from '@mui/icons-material';

const LeadDetailPage = () => {
  const { id } = useParams();

  return (
    <Box>
      <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 1 }}>
        Detalle de Lead #{id}
      </Typography>
      <Typography variant="h6" color="text.secondary" sx={{ mb: 4 }}>
        Información completa y conversaciones del prospecto
      </Typography>

      <Alert severity="info" sx={{ mb: 3 }}>
        Esta página está en desarrollo. Aquí se mostrará toda la información del lead y su historial de conversaciones.
      </Alert>

      <Card>
        <CardContent>
          <Box sx={{ textAlign: 'center', py: 6 }}>
            <Person sx={{ fontSize: 80, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h5" color="text.secondary" gutterBottom>
              Vista Detallada del Lead
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Aquí aparecerá toda la información del lead, incluyendo:
            </Typography>
            <Box component="ul" sx={{ textAlign: 'left', maxWidth: 500, mx: 'auto', mt: 2 }}>
              <li>Información personal y de contacto</li>
              <li>Datos de la consulta inmobiliaria</li>
              <li>Estado y clasificación actual</li>
              <li>Historial completo de conversaciones</li>
              <li>Análisis de IA y sentimientos</li>
              <li>Acciones y seguimientos</li>
              <li>Formulario para agregar notas</li>
              <li>Botones para enviar emails/WhatsApp</li>
            </Box>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default LeadDetailPage;