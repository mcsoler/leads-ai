import React, { useState, useEffect } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  Button,
  Alert,
  CircularProgress,
  Divider,
  Paper,
  Grid,
  IconButton,
  InputAdornment,
  Chip,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  List,
  ListItem,
  ListItemText,
  Tooltip
} from '@mui/material';
import {
  WhatsApp as WhatsAppIcon,
  Visibility,
  VisibilityOff,
  Save as SaveIcon,
  Biotech as TestIcon,
  Info as InfoIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  ContentCopy as CopyIcon
} from '@mui/icons-material';
import apiService from '../services/apiService';

const WhatsAppConfigPage = () => {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [config, setConfig] = useState({
    access_token: '',
    phone_number_id: '',
    verify_token: '',
    business_id: '',
    is_configured: false
  });
  const [originalConfig, setOriginalConfig] = useState({});
  const [showTokens, setShowTokens] = useState({
    access_token: false,
    verify_token: false
  });
  const [alert, setAlert] = useState({ show: false, type: 'info', message: '' });
  const [testPhone, setTestPhone] = useState('');
  const [showTestDialog, setShowTestDialog] = useState(false);
  const [webhookInfo, setWebhookInfo] = useState(null);
  const [showWebhookDialog, setShowWebhookDialog] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      setLoading(true);
      const response = await apiService.get('/whatsapp-config/config');
      setConfig(response.data);
      setOriginalConfig(response.data);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching WhatsApp config:', error);
      setAlert({
        show: true,
        type: 'error',
        message: error.response?.data?.error || 'Error al cargar configuración'
      });
      setLoading(false);
    }
  };

  const handleInputChange = (field, value) => {
    setConfig(prev => ({ ...prev, [field]: value }));
  };

  const handleSave = async () => {
    try {
      setSaving(true);
      setAlert({ show: false });

      // Validación básica
      if (!config.access_token || !config.phone_number_id || !config.verify_token) {
        setAlert({
          show: true,
          type: 'error',
          message: 'Todos los campos obligatorios deben ser completados'
        });
        setSaving(false);
        return;
      }

      await apiService.post('/whatsapp-config/config', config);
      
      setAlert({
        show: true,
        type: 'success',
        message: '✅ Configuración guardada correctamente'
      });
      
      // Recargar configuración
      await fetchConfig();
    } catch (error) {
      console.error('Error saving config:', error);
      setAlert({
        show: true,
        type: 'error',
        message: error.response?.data?.error || 'Error al guardar configuración'
      });
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    if (!testPhone) {
      setAlert({
        show: true,
        type: 'warning',
        message: 'Por favor ingresa un número de teléfono para la prueba'
      });
      return;
    }

    try {
      setTesting(true);
      setAlert({ show: false });

      const response = await apiService.post('/whatsapp-config/config/test', {
        phone_number: testPhone
      });

      if (response.data.success) {
        setAlert({
          show: true,
          type: 'success',
          message: `✅ Mensaje de prueba enviado correctamente. ID: ${response.data.message_id}`
        });
        setShowTestDialog(false);
        setTestPhone('');
      } else {
        setAlert({
          show: true,
          type: 'error',
          message: `❌ Error: ${response.data.error}`
        });
      }
    } catch (error) {
      console.error('Error testing connection:', error);
      setAlert({
        show: true,
        type: 'error',
        message: error.response?.data?.error || 'Error al enviar mensaje de prueba'
      });
    } finally {
      setTesting(false);
    }
  };

  const fetchWebhookInfo = async () => {
    try {
      const response = await apiService.get('/whatsapp-config/webhook/info');
      setWebhookInfo(response.data);
      setShowWebhookDialog(true);
    } catch (error) {
      console.error('Error fetching webhook info:', error);
      setAlert({
        show: true,
        type: 'error',
        message: 'Error al obtener información del webhook'
      });
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    setAlert({
      show: true,
      type: 'info',
      message: '📋 Copiado al portapapeles'
    });
  };

  const hasChanges = JSON.stringify(config) !== JSON.stringify(originalConfig);

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box>
      <Box mb={3} display="flex" alignItems="center" justifyContent="space-between">
        <Box display="flex" alignItems="center">
          <WhatsAppIcon sx={{ fontSize: 40, color: '#25D366', mr: 2 }} />
          <div>
            <Typography variant="h4" fontWeight="bold">
              Configuración de WhatsApp Business
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Configura la integración con WhatsApp Business API
            </Typography>
          </div>
        </Box>
        
        {config.is_configured && (
          <Chip
            icon={<CheckCircleIcon />}
            label="Configurado"
            color="success"
            variant="outlined"
          />
        )}
      </Box>

      {alert.show && (
        <Alert severity={alert.type} onClose={() => setAlert({ ...alert, show: false })} sx={{ mb: 3 }}>
          {alert.message}
        </Alert>
      )}

      <Grid container spacing={3}>
        {/* Configuración Principal */}
        <Grid item xs={12} md={8}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight="bold">
                Credenciales de API
              </Typography>
              <Typography variant="body2" color="text.secondary" mb={3}>
                Obtén estas credenciales desde Meta for Developers
              </Typography>

              <Box component="form" noValidate autoComplete="off">
                <TextField
                  fullWidth
                  label="Access Token *"
                  value={config.access_token}
                  onChange={(e) => handleInputChange('access_token', e.target.value)}
                  type={showTokens.access_token ? 'text' : 'password'}
                  margin="normal"
                  placeholder="EAAxxxxxxxxxx..."
                  helperText="Token de acceso permanente de WhatsApp Business API"
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton
                          onClick={() => setShowTokens(prev => ({ ...prev, access_token: !prev.access_token }))}
                          edge="end"
                        >
                          {showTokens.access_token ? <VisibilityOff /> : <Visibility />}
                        </IconButton>
                      </InputAdornment>
                    )
                  }}
                />

                <TextField
                  fullWidth
                  label="Phone Number ID *"
                  value={config.phone_number_id}
                  onChange={(e) => handleInputChange('phone_number_id', e.target.value)}
                  margin="normal"
                  placeholder="1234567890123456"
                  helperText="ID del número de teléfono de WhatsApp Business"
                />

                <TextField
                  fullWidth
                  label="Verify Token *"
                  value={config.verify_token}
                  onChange={(e) => handleInputChange('verify_token', e.target.value)}
                  type={showTokens.verify_token ? 'text' : 'password'}
                  margin="normal"
                  placeholder="mi_token_secreto_123"
                  helperText="Token personalizado para verificación de webhook"
                  InputProps={{
                    endAdornment: (
                      <InputAdornment position="end">
                        <IconButton
                          onClick={() => setShowTokens(prev => ({ ...prev, verify_token: !prev.verify_token }))}
                          edge="end"
                        >
                          {showTokens.verify_token ? <VisibilityOff /> : <Visibility />}
                        </IconButton>
                      </InputAdornment>
                    )
                  }}
                />

                <TextField
                  fullWidth
                  label="Business ID (Opcional)"
                  value={config.business_id}
                  onChange={(e) => handleInputChange('business_id', e.target.value)}
                  margin="normal"
                  placeholder="1234567890123456"
                  helperText="ID de la cuenta de WhatsApp Business (opcional)"
                />

                <Box mt={3} display="flex" gap={2}>
                  <Button
                    variant="contained"
                    color="primary"
                    startIcon={saving ? <CircularProgress size={20} /> : <SaveIcon />}
                    onClick={handleSave}
                    disabled={saving || !hasChanges}
                    fullWidth
                  >
                    {saving ? 'Guardando...' : 'Guardar Configuración'}
                  </Button>

                  <Button
                    variant="outlined"
                    startIcon={<TestIcon />}
                    onClick={() => setShowTestDialog(true)}
                    disabled={!config.is_configured}
                  >
                    Probar Conexión
                  </Button>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Panel de Información */}
        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight="bold">
                <InfoIcon sx={{ verticalAlign: 'middle', mr: 1 }} />
                Instrucciones
              </Typography>
              
              <Divider sx={{ my: 2 }} />

              <Typography variant="body2" paragraph>
                <strong>1. Crear App en Meta</strong>
                <br />
                Ve a developers.facebook.com y crea una app Business
              </Typography>

              <Typography variant="body2" paragraph>
                <strong>2. Configurar WhatsApp</strong>
                <br />
                Agrega el producto WhatsApp a tu app
              </Typography>

              <Typography variant="body2" paragraph>
                <strong>3. Obtener Credenciales</strong>
                <br />
                Copia el Access Token y Phone Number ID
              </Typography>

              <Typography variant="body2" paragraph>
                <strong>4. Configurar Webhook</strong>
                <br />
                <Button
                  size="small"
                  variant="outlined"
                  onClick={fetchWebhookInfo}
                  fullWidth
                  sx={{ mt: 1 }}
                >
                  Ver Configuración Webhook
                </Button>
              </Typography>

              <Alert severity="info" sx={{ mt: 2 }}>
                <Typography variant="caption">
                  Necesitas una cuenta de WhatsApp Business aprobada para producción.
                </Typography>
              </Alert>
            </CardContent>
          </Card>

          {config.is_configured && (
            <Card sx={{ mt: 2 }}>
              <CardContent>
                <Typography variant="h6" gutterBottom fontWeight="bold" color="success.main">
                  <CheckCircleIcon sx={{ verticalAlign: 'middle', mr: 1 }} />
                  Estado: Activo
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  WhatsApp Business está correctamente configurado y listo para recibir mensajes.
                </Typography>
              </CardContent>
            </Card>
          )}
        </Grid>
      </Grid>

      {/* Dialog de Prueba de Conexión */}
      <Dialog open={showTestDialog} onClose={() => setShowTestDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Probar Conexión de WhatsApp</DialogTitle>
        <DialogContent>
          <Typography variant="body2" color="text.secondary" paragraph>
            Envía un mensaje de prueba para verificar que la configuración es correcta.
          </Typography>
          <TextField
            fullWidth
            label="Número de Teléfono"
            value={testPhone}
            onChange={(e) => setTestPhone(e.target.value)}
            placeholder="+52 55 1234 5678"
            helperText="Ingresa el número en formato internacional"
            margin="normal"
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowTestDialog(false)}>Cancelar</Button>
          <Button
            variant="contained"
            onClick={handleTest}
            disabled={testing || !testPhone}
            startIcon={testing ? <CircularProgress size={20} /> : <TestIcon />}
          >
            {testing ? 'Enviando...' : 'Enviar Prueba'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Dialog de Información de Webhook */}
      <Dialog open={showWebhookDialog} onClose={() => setShowWebhookDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>Configuración del Webhook</DialogTitle>
        <DialogContent>
          {webhookInfo && (
            <Box>
              <Typography variant="body2" color="text.secondary" paragraph>
                Configura estos valores en tu app de Meta for Developers:
              </Typography>

              <Paper variant="outlined" sx={{ p: 2, mb: 2, bgcolor: 'grey.50' }}>
                <Typography variant="caption" color="text.secondary">
                  Callback URL:
                </Typography>
                <Box display="flex" alignItems="center" gap={1}>
                  <Typography variant="body1" fontFamily="monospace" sx={{ wordBreak: 'break-all' }}>
                    {webhookInfo.webhook_url}
                  </Typography>
                  <Tooltip title="Copiar">
                    <IconButton size="small" onClick={() => copyToClipboard(webhookInfo.webhook_url)}>
                      <CopyIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </Box>
              </Paper>

              <Paper variant="outlined" sx={{ p: 2, mb: 2, bgcolor: 'grey.50' }}>
                <Typography variant="caption" color="text.secondary">
                  Verify Token:
                </Typography>
                <Box display="flex" alignItems="center" gap={1}>
                  <Typography variant="body1" fontFamily="monospace">
                    {webhookInfo.verify_token}
                  </Typography>
                  <Tooltip title="Copiar">
                    <IconButton size="small" onClick={() => copyToClipboard(webhookInfo.verify_token)}>
                      <CopyIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                </Box>
              </Paper>

              <Divider sx={{ my: 2 }} />

              <Typography variant="subtitle2" gutterBottom fontWeight="bold">
                Pasos de Configuración:
              </Typography>
              <List dense>
                {Object.entries(webhookInfo.instructions).map(([key, value]) => (
                  <ListItem key={key}>
                    <ListItemText
                      primary={value}
                      primaryTypographyProps={{ variant: 'body2' }}
                    />
                  </ListItem>
                ))}
              </List>
            </Box>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowWebhookDialog(false)}>Cerrar</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default WhatsAppConfigPage;
