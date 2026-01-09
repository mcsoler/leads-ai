import React from 'react';
import {
  Box,
  Typography,
  Card,
  CardContent,
  Alert,
} from '@mui/material';
import { SmartToy } from '@mui/icons-material';

const AIConfigPage = () => {
  return (
    <Box>
      <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 1 }}>
        Configuración de IA
      </Typography>
      <Typography variant="h6" color="text.secondary" sx={{ mb: 4 }}>
        Configura los parámetros de inteligencia artificial del sistema
      </Typography>

      <Alert severity="info" sx={{ mb: 3 }}>
        Esta página está en desarrollo. Aquí se configurarán todos los aspectos de la IA.
      </Alert>

      <Card>
        <CardContent>
          <Box sx={{ textAlign: 'center', py: 6 }}>
            <SmartToy sx={{ fontSize: 80, color: 'text.secondary', mb: 2 }} />
            <Typography variant="h5" color="text.secondary" gutterBottom>
              Configuración de Inteligencia Artificial
            </Typography>
            <Typography variant="body1" color="text.secondary" sx={{ mb: 3 }}>
              Aquí aparecerá la configuración completa de IA, incluyendo:
            </Typography>
            <Box component="ul" sx={{ textAlign: 'left', maxWidth: 500, mx: 'auto', mt: 2 }}>
              <li>Configuración de API Keys (OpenAI, Claude, Gemini)</li>
              <li>Parámetros de clasificación automática</li>
              <li>Plantillas de respuestas automáticas</li>
              <li>Configuración de análisis de sentimientos</li>
              <li>Pruebas de conexión con APIs</li>
              <li>Estadísticas de precisión de IA</li>
              <li>Configuración de triggers automáticos</li>
              <li>Personalización de prompts</li>
            </Box>
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
};

export default AIConfigPage;