# Etapa de build
FROM node:18-alpine AS builder

# Argumento para la URL de la API
ARG VITE_API_BASE_URL=http://localhost:5001/api

# Establecer variable de entorno
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

# Crear directorio de trabajo
WORKDIR /app

# Copiar package files
COPY package*.json ./

# Instalar dependencias
RUN npm ci

# Copiar el código fuente
COPY . .

# Build de la aplicación
RUN npm run build

# Etapa de producción con Nginx
FROM nginx:alpine

# Copiar archivos buildeados desde la etapa anterior
COPY --from=builder /app/dist /usr/share/nginx/html

# Copiar configuración personalizada de nginx
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Exponer puerto 81
EXPOSE 81

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget --quiet --tries=1 --spider http://localhost:81/ || exit 1

# Comando para iniciar nginx
CMD ["nginx", "-g", "daemon off;"]