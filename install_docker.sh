#!/bin/bash

# Docker Installation Script for Ubuntu
# Luxury Demand Forecasting System

set -e

echo "======================================================================"
echo "🐳 DOCKER INSTALLATION SCRIPT"
echo "======================================================================"
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    echo -e "${RED}Please do not run this script as root${NC}"
    echo "Run as: ./install_docker.sh"
    exit 1
fi

# Check if Docker is already installed
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✓ Docker is already installed${NC}"
    docker --version
    
    if command -v docker-compose &> /dev/null; then
        echo -e "${GREEN}✓ Docker Compose is already installed${NC}"
        docker-compose --version
    fi
    
    echo ""
    echo -e "${BLUE}Docker is ready to use!${NC}"
    echo "Next step: ./setup.sh"
    exit 0
fi

echo -e "${YELLOW}Docker is not installed. Starting installation...${NC}"
echo ""

# Update package index
echo -e "${YELLOW}Step 1: Updating package index...${NC}"
sudo apt update

# Install Docker
echo -e "${YELLOW}Step 2: Installing Docker...${NC}"
sudo apt install -y docker.io

# Install Docker Compose
echo -e "${YELLOW}Step 3: Installing Docker Compose...${NC}"
sudo apt install -y docker-compose

# Start Docker service
echo -e "${YELLOW}Step 4: Starting Docker service...${NC}"
sudo systemctl start docker
sudo systemctl enable docker

# Add current user to docker group
echo -e "${YELLOW}Step 5: Adding user to docker group...${NC}"
sudo usermod -aG docker $USER

echo ""
echo "======================================================================"
echo -e "${GREEN}✓ DOCKER INSTALLATION COMPLETE!${NC}"
echo "======================================================================"
echo ""

# Verify installation
echo -e "${BLUE}Installed versions:${NC}"
docker --version
docker-compose --version

echo ""
echo -e "${YELLOW}⚠️  IMPORTANT:${NC}"
echo "You need to log out and log back in for group changes to take effect."
echo ""
echo "Alternatively, run this command to apply changes immediately:"
echo -e "${BLUE}  newgrp docker${NC}"
echo ""
echo "After that, you can run:"
echo -e "${BLUE}  ./setup.sh${NC}"
echo ""
echo "======================================================================"
