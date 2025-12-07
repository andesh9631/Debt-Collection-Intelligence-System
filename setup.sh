#!/bin/bash

# Contract Intelligence API Setup Script
# Initializes project structure and dependencies

set -e

echo "========================================"
echo "Contract Intelligence API Setup"
echo "========================================"
echo ""

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Docker is installed
echo -e "${BLUE}Checking prerequisites...${NC}"
if ! command -v docker &> /dev/null; then
    echo -e "${YELLOW}Warning: Docker is not installed${NC}"
    echo "Please install Docker from https://www.docker.com/get-started"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${YELLOW}Warning: Docker Compose is not installed${NC}"
    echo "Please install Docker Compose"
    exit 1
fi

echo -e "${GREEN}✓ Docker and Docker Compose found${NC}"

# Create directory structure
echo -e "\n${BLUE}Creating directory structure...${NC}"
mkdir -p models
mkdir -p services
mkdir -p database
mkdir -p data
mkdir -p test_contracts

echo -e "${GREEN}✓ Directories created${NC}"

# Create __init__.py files
echo -e "\n${BLUE}Creating Python package files...${NC}"
cat > models/__init__.py << 'EOF'
"""Contract Intelligence API - Models Package"""
EOF

cat > services/__init__.py << 'EOF'
"""Contract Intelligence API - Services Package"""
EOF

cat > database/__init__.py << 'EOF'
"""Contract Intelligence API - Database Package"""
EOF

echo -e "${GREEN}✓ Package files created${NC}"

# Setup environment file
echo -e "\n${BLUE}Setting up environment configuration...${NC}"
if [ ! -f .env ]; then
    cp .env.example .env
    echo -e "${GREEN}✓ Created .env file${NC}"
    echo -e "${YELLOW}  Edit .env to add your ANTHROPIC_API_KEY (optional)${NC}"
else
    echo -e "${YELLOW}  .env already exists, skipping${NC}"
fi

# Make scripts executable
echo -e "\n${BLUE}Making scripts executable...${NC}"
chmod +x test_api.sh
echo -e "${GREEN}✓ Scripts are executable${NC}"

# Create .gitignore if it doesn't exist
if [ ! -f .gitignore ]; then
    echo -e "\n${BLUE}Creating .gitignore...${NC}"
    cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*.so
.Python
venv/
ENV/
*.egg-info/

# Environment
.env

# Database
*.db
*.db-journal
data/

# IDE
.vscode/
.idea/

# OS
.DS_Store

# Test files
test_contracts/*.pdf
EOF
    echo -e "${GREEN}✓ .gitignore created${NC}"
fi

# Summary
echo ""
echo "========================================"
echo -e "${GREEN}Setup Complete!${NC}"
echo "========================================"
echo ""
echo "Next steps:"
echo ""
echo "1. (Optional) Edit .env and add your Anthropic API key:"
echo -e "   ${BLUE}nano .env${NC}"
echo ""
echo "2. Build and start the API:"
echo -e "   ${BLUE}docker-compose up --build${NC}"
echo ""
echo "3. Visit the API documentation:"
echo -e "   ${BLUE}http://localhost:8000/docs${NC}"
echo ""
echo "4. Run tests:"
echo -e "   ${BLUE}./test_api.sh${NC}"
echo ""
echo "For more information:"
echo "  - README.md: Full documentation"
echo "  - QUICKSTART.md: Quick start guide"
echo "  - API_EXAMPLES.md: Usage examples"
echo "  - PROJECT_SUMMARY.md: Architecture details"
echo ""
echo "Happy contract analyzing! 🚀"