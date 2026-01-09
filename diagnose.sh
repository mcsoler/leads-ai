#!/bin/bash

echo "=================================="
echo "DIAGNÓSTICO LEADS AI"
echo "=================================="
echo ""

echo "1. Estado de contenedores:"
docker-compose ps
echo ""

echo "2. Verificando conectividad al backend:"
curl -s http://localhost:5001/api/users/profile -H "Authorization: Bearer fake_token" | jq . || echo "Backend no responde"
echo ""

echo "3. Probando login directo:"
curl -s -X POST http://localhost:5001/api/users/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@leads-ai.com","password":"admin123"}' | jq .
echo ""

echo "4. Verificando frontend:"
curl -s -I http://localhost:3001 | head -n 5
echo ""

echo "5. Logs recientes del backend (últimas 10 líneas):"
docker-compose logs --tail=10 backend
echo ""

echo "=================================="
echo "FIN DEL DIAGNÓSTICO"
echo "=================================="
