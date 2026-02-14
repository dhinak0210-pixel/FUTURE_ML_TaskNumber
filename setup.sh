#!/bin/bash

# Luxury Demand Forecasting System - Quick Setup Script
# This script sets up the environment and starts all services

set -e  # Exit on error

echo "======================================================================"
echo "🏆 LUXURY DEMAND FORECASTING SYSTEM - QUICK SETUP"
echo "======================================================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Step 1: Check prerequisites
echo -e "${YELLOW}Step 1: Checking prerequisites...${NC}"
command -v docker >/dev/null 2>&1 || { echo -e "${RED}Error: Docker is not installed${NC}"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo -e "${RED}Error: Docker Compose is not installed${NC}"; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo -e "${RED}Error: Python 3 is not installed${NC}"; exit 1; }
echo -e "${GREEN}✓ All prerequisites met${NC}"
echo ""

# Step 2: Set up environment
echo -e "${YELLOW}Step 2: Setting up environment...${NC}"
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo -e "${GREEN}✓ .env file created${NC}"
else
    echo -e "${GREEN}✓ .env file already exists${NC}"
fi
echo ""

# Step 3: Create necessary directories
echo -e "${YELLOW}Step 3: Creating directories...${NC}"
mkdir -p data/{raw,processed,features}
mkdir -p logs
mkdir -p models/cache
mkdir -p mlflow/artifacts
echo -e "${GREEN}✓ Directories created${NC}"
echo ""

# Step 4: Start Docker services
echo -e "${YELLOW}Step 4: Starting Docker services...${NC}"
echo "This may take a few minutes on first run..."
docker-compose up -d

# Wait for services to be healthy
echo "Waiting for services to be ready..."
sleep 10

# Check service health
echo "Checking service health..."
docker-compose ps
echo ""

# Step 5: Verify services
echo -e "${YELLOW}Step 5: Verifying services...${NC}"

# Check PostgreSQL
if docker-compose exec -T postgres pg_isready -U luxury_user > /dev/null 2>&1; then
    echo -e "${GREEN}✓ PostgreSQL is ready${NC}"
else
    echo -e "${RED}✗ PostgreSQL is not ready${NC}"
fi

# Check Redis
if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Redis is ready${NC}"
else
    echo -e "${RED}✗ Redis is not ready${NC}"
fi

# Check API
sleep 5
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ API is ready${NC}"
else
    echo -e "${YELLOW}⚠ API is starting (may take a few more seconds)${NC}"
fi

echo ""

# Step 6: Display access information
echo "======================================================================"
echo -e "${GREEN}✓ SETUP COMPLETE!${NC}"
echo "======================================================================"
echo ""
echo "🌐 Access Points:"
echo "  • API Documentation:  http://localhost:8000/docs"
echo "  • API Health Check:   http://localhost:8000/health"
echo "  • MLflow UI:          http://localhost:5000"
echo "  • Grafana:            http://localhost:3000 (admin/admin)"
echo "  • Prometheus:         http://localhost:9090"
echo ""
echo "📊 Quick Commands:"
echo "  • View logs:          docker-compose logs -f api"
echo "  • Stop services:      docker-compose down"
echo "  • Restart services:   docker-compose restart"
echo "  • Run demo:           python3 quickstart.py"
echo ""
echo "📚 Documentation:"
echo "  • README.md"
echo "  • IMPLEMENTATION_GUIDE.md"
echo "  • PROJECT_SUMMARY.md"
echo ""
echo "🚀 Next Steps:"
echo "  1. Open http://localhost:8000/docs in your browser"
echo "  2. Test the /predict endpoint"
echo "  3. Review the business summary at /business-summary"
echo ""
echo "======================================================================"
