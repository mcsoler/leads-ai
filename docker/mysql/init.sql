-- Script de inicialización para MySQL
-- Este script se ejecuta automáticamente cuando se crea el contenedor por primera vez

-- Asegurarse de que la base de datos existe
CREATE DATABASE IF NOT EXISTS leads_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Usar la base de datos
USE leads_ai;

-- Configuraciones de MySQL
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- Crear índices adicionales si es necesario
-- (SQLAlchemy creará las tablas automáticamente en el primer arranque)

-- Mensajes de confirmación
SELECT 'Database initialized successfully!' AS message;