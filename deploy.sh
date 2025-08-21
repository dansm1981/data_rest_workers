#!/bin/bash

# UK Restaurants Data Platform - Deployment Script
# This script automates the deployment to Railway

set -e  # Exit on any error

echo "🚀 Starting deployment to Railway..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Railway CLI is installed
check_railway_cli() {
    if ! command -v railway &> /dev/null; then
        print_error "Railway CLI is not installed. Please install it first:"
        echo "npm install -g @railway/cli"
        exit 1
    fi
    print_success "Railway CLI is installed"
}

# Check if we're in the right directory
check_directory() {
    if [ ! -f "backend/Dockerfile" ]; then
        print_error "Please run this script from the project root directory"
        exit 1
    fi
    print_success "Directory structure looks good"
}

# Check environment variables
check_env_vars() {
    print_status "Checking environment variables..."
    
    # Check if .env file exists
    if [ ! -f "backend/.env" ]; then
        print_warning "No .env file found. Creating from template..."
        cp backend/env.example backend/.env
        print_warning "Please update backend/.env with your actual credentials before deploying"
    fi
    
    # Check required environment variables
    required_vars=("SUPABASE_URL" "SUPABASE_KEY" "DATABASE_URL" "SECRET_KEY")
    
    for var in "${required_vars[@]}"; do
        if ! grep -q "^${var}=" backend/.env; then
            print_warning "Missing required environment variable: $var"
        fi
    done
}

# Login to Railway
login_railway() {
    print_status "Logging in to Railway..."
    if ! railway login; then
        print_error "Failed to login to Railway"
        exit 1
    fi
    print_success "Logged in to Railway"
}

# Initialize Railway project
init_railway() {
    print_status "Initializing Railway project..."
    
    # Check if already linked
    if [ -f ".railway" ]; then
        print_status "Project already linked to Railway"
        return
    fi
    
    # Link to existing project or create new one
    if railway link; then
        print_success "Linked to Railway project"
    else
        print_error "Failed to link to Railway project"
        exit 1
    fi
}

# Set environment variables
set_env_vars() {
    print_status "Setting environment variables..."
    
    # Read from .env file and set in Railway
    if [ -f "backend/.env" ]; then
        while IFS='=' read -r key value; do
            # Skip comments and empty lines
            if [[ ! $key =~ ^# ]] && [[ -n $key ]]; then
                # Remove quotes from value
                value=$(echo "$value" | sed 's/^"//;s/"$//;s/^'"'"'//;s/'"'"'$//')
                print_status "Setting $key"
                railway variables set "$key=$value"
            fi
        done < backend/.env
        print_success "Environment variables set"
    else
        print_warning "No .env file found. Please set environment variables manually in Railway dashboard"
    fi
}

# Deploy to Railway
deploy() {
    print_status "Deploying to Railway..."
    
    # Change to backend directory
    cd backend
    
    # Deploy
    if railway up; then
        print_success "Deployment successful!"
        
        # Get the deployment URL
        DEPLOY_URL=$(railway status --json | grep -o '"url":"[^"]*"' | cut -d'"' -f4)
        if [ -n "$DEPLOY_URL" ]; then
            print_success "Your application is available at: $DEPLOY_URL"
            print_success "API Documentation: $DEPLOY_URL/docs"
            print_success "Health Check: $DEPLOY_URL/health"
        fi
    else
        print_error "Deployment failed"
        exit 1
    fi
    
    # Go back to root directory
    cd ..
}

# Post-deployment checks
post_deployment_checks() {
    print_status "Running post-deployment checks..."
    
    # Get the deployment URL
    DEPLOY_URL=$(railway status --json | grep -o '"url":"[^"]*"' | cut -d'"' -f4)
    
    if [ -n "$DEPLOY_URL" ]; then
        # Check health endpoint
        print_status "Checking health endpoint..."
        if curl -f -s "$DEPLOY_URL/health" > /dev/null; then
            print_success "Health check passed"
        else
            print_warning "Health check failed - application may still be starting up"
        fi
        
        # Check API documentation
        print_status "Checking API documentation..."
        if curl -f -s "$DEPLOY_URL/docs" > /dev/null; then
            print_success "API documentation is accessible"
        else
            print_warning "API documentation not accessible"
        fi
    fi
}

# Main deployment flow
main() {
    echo "🏗️  UK Restaurants Data Platform - Railway Deployment"
    echo "=================================================="
    
    check_railway_cli
    check_directory
    check_env_vars
    login_railway
    init_railway
    set_env_vars
    deploy
    post_deployment_checks
    
    echo ""
    print_success "Deployment completed successfully!"
    echo ""
    echo "Next steps:"
    echo "1. Set up your Supabase database with the provided schema"
    echo "2. Run the database setup script: python scripts/setup_database.py"
    echo "3. Import your restaurant data: python scripts/import_restaurants.py"
    echo "4. Start the background workers for data processing"
    echo ""
    echo "For more information, check the README.md file"
}

# Run main function
main "$@"
