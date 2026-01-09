import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  Button,
  Alert,
  CircularProgress,
  Chip,
  IconButton,
  Tooltip,
} from '@mui/material';
import {
  TrendingUp,
  People,
  ContactPhone,
  CheckCircle,
  Warning,
  Refresh,
  Add,
  SmartToy,
  Email,
  WhatsApp,
} from '@mui/icons-material';
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer } from 'recharts';

import { useDashboard } from '../hooks/useDashboard';
import { useAuth } from '../contexts/AuthContext';

const DashboardPage = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { stats, loading, error, refreshStats } = useDashboard();

  if (loading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
        <Typography variant="h6" sx={{ ml: 2 }}>
          Cargando estadísticas...
        </Typography>
      </Box>
    );
  }

  if (error) {
    return (
      <Box>
        <Alert severity="error" sx={{ mb: 3 }}>
          {error.message}
        </Alert>
        <Button variant="outlined" onClick={refreshStats} startIcon={<Refresh />}>
          Reintentar
        </Button>
      </Box>
    );
  }

  // Datos para gráficos
  const urgencyData = stats?.urgency_stats ? [
    { name: 'Urgente', value: stats.urgency_stats.urgent, color: '#f44336' },
    { name: 'Alta', value: stats.urgency_stats.high, color: '#ff9800' },
    { name: 'Media', value: stats.urgency_stats.medium, color: '#ffc107' },
    { name: 'Baja', value: stats.urgency_stats.low, color: '#9c27b0' },
  ] : [];

  const channelData = stats?.channel_stats ? Object.entries(stats.channel_stats).map(([key, value]) => ({
    name: key.replace('_', ' ').toUpperCase(),
    value,
  })) : [];

  return (
    <Box className="fade-in">
      {/* Header */}
      <Box sx={{ mb: 4, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 600, mb: 1 }}>
            ¡Bienvenido, {user?.first_name}! 👋
          </Typography>
          <Typography variant="h6" color="text.secondary" sx={{ fontWeight: 400 }}>
            Aquí tienes un resumen de tu sistema de leads
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Tooltip title="Actualizar estadísticas">
            <IconButton onClick={refreshStats} size="large">
              <Refresh />
            </IconButton>
          </Tooltip>
          {user?.role === 'admin' && (
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => navigate('/leads')}
              sx={{ ml: 2 }}
            >
              Nuevo Lead
            </Button>
          )}
        </Box>
      </Box>

      {/* Tarjetas de estadísticas principales */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} sm={6} md={3}>
          <Card className="stat-card">
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Box
                  sx={{
                    p: 1,
                    borderRadius: 2,
                    backgroundColor: 'primary.main',
                    color: 'white',
                    mr: 2,
                  }}
                >
                  <People />
                </Box>
                <Typography color="text.secondary" variant="h6">
                  Total Leads
                </Typography>
              </Box>
              <Typography variant="h3" component="div" className="stat-value text-primary">
                {stats?.stats?.total_leads || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Leads registrados en el sistema
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card className="stat-card">
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Box
                  sx={{
                    p: 1,
                    borderRadius: 2,
                    backgroundColor: 'info.main',
                    color: 'white',
                    mr: 2,
                  }}
                >
                  <ContactPhone />
                </Box>
                <Typography color="text.secondary" variant="h6">
                  Nuevos
                </Typography>
              </Box>
              <Typography variant="h3" component="div" className="stat-value text-info">
                {stats?.stats?.new_leads || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Sin procesar
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card className="stat-card">
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Box
                  sx={{
                    p: 1,
                    borderRadius: 2,
                    backgroundColor: 'success.main',
                    color: 'white',
                    mr: 2,
                  }}
                >
                  <CheckCircle />
                </Box>
                <Typography color="text.secondary" variant="h6">
                  Convertidos
                </Typography>
              </Box>
              <Typography variant="h3" component="div" className="stat-value text-success">
                {stats?.stats?.closed_won || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Ventas exitosas
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <Card className="stat-card">
            <CardContent>
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                <Box
                  sx={{
                    p: 1,
                    borderRadius: 2,
                    backgroundColor: 'warning.main',
                    color: 'white',
                    mr: 2,
                  }}
                >
                  <Warning />
                </Box>
                <Typography color="text.secondary" variant="h6">
                  Urgentes
                </Typography>
              </Box>
              <Typography variant="h3" component="div" className="stat-value text-warning">
                {stats?.urgency_stats?.urgent || 0}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Requieren atención inmediata
              </Typography>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Segunda fila de estadísticas */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 3, fontWeight: 600 }}>
                Tasa de Conversión
              </Typography>
              <Box sx={{ textAlign: 'center' }}>
                <Typography variant="h2" color="primary.main" sx={{ fontWeight: 700 }}>
                  {stats?.stats?.conversion_rate || 0}%
                </Typography>
                <Typography variant="body1" color="text.secondary" sx={{ mt: 1 }}>
                  Leads convertidos a ventas
                </Typography>
                {stats?.stats?.conversion_rate > 20 ? (
                  <Chip 
                    label="Excelente" 
                    color="success" 
                    sx={{ mt: 2 }}
                    icon={<TrendingUp />}
                  />
                ) : stats?.stats?.conversion_rate > 10 ? (
                  <Chip 
                    label="Bueno" 
                    color="primary" 
                    sx={{ mt: 2 }}
                  />
                ) : (
                  <Chip 
                    label="Mejorable" 
                    color="warning" 
                    sx={{ mt: 2 }}
                  />
                )}
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 3, fontWeight: 600 }}>
                Alertas del Sistema
              </Typography>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
                <Alert severity="info" sx={{ backgroundColor: 'info.light' }}>
                  <Typography variant="body2">
                    <strong>{stats?.alerts?.recent_leads || 0}</strong> leads nuevos en las últimas 24 horas
                  </Typography>
                </Alert>
                
                {stats?.alerts?.needs_follow_up > 0 && (
                  <Alert severity="warning">
                    <Typography variant="body2">
                      <strong>{stats.alerts.needs_follow_up}</strong> leads necesitan seguimiento
                    </Typography>
                  </Alert>
                )}

                {stats?.urgency_stats?.urgent > 0 && (
                  <Alert severity="error">
                    <Typography variant="body2">
                      <strong>{stats.urgency_stats.urgent}</strong> leads marcados como urgentes
                    </Typography>
                  </Alert>
                )}
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* Gráficos */}
      <Grid container spacing={3} sx={{ mb: 4 }}>
        {/* Gráfico de urgencia */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 3, fontWeight: 600 }}>
                Distribución por Urgencia
              </Typography>
              {urgencyData.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={urgencyData}
                      cx="50%"
                      cy="50%"
                      outerRadius={100}
                      fill="#8884d8"
                      dataKey="value"
                      label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                    >
                      {urgencyData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <RechartsTooltip />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <Box sx={{ textAlign: 'center', py: 4 }}>
                  <Typography color="text.secondary">
                    No hay datos disponibles
                  </Typography>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>

        {/* Gráfico de canales */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ mb: 3, fontWeight: 600 }}>
                Leads por Canal
              </Typography>
              {channelData.length > 0 ? (
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={channelData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip />
                    <Bar dataKey="value" fill="#1976d2" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <Box sx={{ textAlign: 'center', py: 4 }}>
                  <Typography color="text.secondary">
                    No hay datos disponibles
                  </Typography>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {/* IA Stats */}
      {stats?.aiStats && (
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" sx={{ mb: 3, fontWeight: 600, display: 'flex', alignItems: 'center' }}>
                  <SmartToy sx={{ mr: 1, color: 'primary.main' }} />
                  Estadísticas de Inteligencia Artificial
                </Typography>
                <Grid container spacing={3}>
                  <Grid item xs={12} sm={3}>
                    <Box sx={{ textAlign: 'center' }}>
                      <Typography variant="h4" color="primary.main" sx={{ fontWeight: 600 }}>
                        {stats.aiStats.classification_rate}%
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Leads Clasificados
                      </Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={12} sm={3}>
                    <Box sx={{ textAlign: 'center' }}>
                      <Typography variant="h4" color="success.main" sx={{ fontWeight: 600 }}>
                        {stats.aiStats.classification_accuracy}%
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Precisión IA
                      </Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={12} sm={3}>
                    <Box sx={{ textAlign: 'center' }}>
                      <Typography variant="h4" color="info.main" sx={{ fontWeight: 600 }}>
                        {stats.aiStats.classified_leads}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Procesados por IA
                      </Typography>
                    </Box>
                  </Grid>
                  <Grid item xs={12} sm={3}>
                    <Box sx={{ textAlign: 'center' }}>
                      <Typography variant="h4" color="warning.main" sx={{ fontWeight: 600 }}>
                        {stats.aiStats.total_leads}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Total Leads
                      </Typography>
                    </Box>
                  </Grid>
                </Grid>
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      )}

      {/* Acciones rápidas */}
      <Box sx={{ mt: 4, textAlign: 'center' }}>
        <Typography variant="h6" sx={{ mb: 2, fontWeight: 600 }}>
          Acciones Rápidas
        </Typography>
        <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center', flexWrap: 'wrap' }}>
          <Button
            variant="outlined"
            startIcon={<People />}
            onClick={() => navigate('/leads')}
          >
            Ver Todos los Leads
          </Button>
          
          <Button
            variant="outlined"
            startIcon={<Warning />}
            onClick={() => navigate('/leads?urgency=urgent')}
            color="warning"
          >
            Leads Urgentes
          </Button>

          {user?.role === 'admin' && (
            <>
              <Button
                variant="outlined"
                startIcon={<SmartToy />}
                onClick={() => navigate('/ai-config')}
                color="primary"
              >
                Configurar IA
              </Button>

              <Button
                variant="outlined"
                startIcon={<ContactPhone />}
                onClick={() => navigate('/users')}
              >
                Gestionar Usuarios
              </Button>
            </>
          )}
        </Box>
      </Box>
    </Box>
  );
};

export default DashboardPage;