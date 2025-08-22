#!/bin/bash

# Environment Variables Setup Script for Railway
# This script helps you set up all required environment variables

set -e

echo "🔐 Setting up Environment Variables for Railway"
echo "=============================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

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

# Check if Railway CLI is available
check_railway_cli() {
    if ! npx @railway/cli --version &> /dev/null; then
        print_error "Railway CLI not available. Please install it first."
        exit 1
    fi
    print_success "Railway CLI is available"
}

# Login to Railway
login_railway() {
    print_status "Logging in to Railway..."
    if npx @railway/cli login --browserless; then
        print_success "Logged in to Railway"
    else
        print_error "Failed to login to Railway"
        exit 1
    fi
}

# Link to Railway project
link_project() {
    print_status "Linking to Railway project..."
    if [ -f ".railway" ]; then
        print_status "Project already linked to Railway"
    else
        if npx @railway/cli link; then
            print_success "Linked to Railway project"
        else
            print_error "Failed to link to Railway project"
            exit 1
        fi
    fi
}

# Set environment variables
set_env_vars() {
    print_status "Setting environment variables..."
    
    # Required variables
    required_vars=(
        "SUPABASE_URL"
        "SUPABASE_KEY" 
        "DATABASE_URL"
        "SECRET_KEY"
    )
    
    # Optional variables with defaults
    optional_vars=(
        "DEBUG=false"
        "LOG_LEVEL=INFO"
        "REDIS_URL=redis://localhost:6379"
        "CRAWL_DELAY_MS=1000"
        "MAX_CONCURRENT_CRAWLS=5"
        "USER_AGENT=UK-Restaurants-Data-Platform/1.0"
        "GEOCODING_PROVIDER=nominatim"
        "LLM_PROVIDER=openai"
        "LLM_MODEL=gpt-3.5-turbo"
        "RATE_LIMIT_REQUESTS=60"
        "RATE_LIMIT_WINDOW=60"
    )
    
    echo ""
    print_warning "You need to provide the following REQUIRED values:"
    echo ""
    
    # Get required values from user
    for var in "${required_vars[@]}"; do
        echo -n "Enter $var: "
        read -r value
        if [ -n "$value" ]; then
            npx @railway/cli variables set "$var" "$value"
            print_success "Set $var"
        else
            print_warning "Skipped $var (you can set it later)"
        fi
    done
    
    echo ""
    print_status "Setting optional variables with defaults..."
    
    # Set optional variables
    for var_default in "${optional_vars[@]}"; do
        IFS='=' read -r var default_value <<< "$var_default"
        npx @railway/cli variables set "$var" "$default_value"
        print_success "Set $var=$default_value"
    done
    
    print_success "Environment variables set successfully!"
}

# Show current variables
show_variables() {
    print_status "Current Railway environment variables:"
    npx @railway/cli variables
}

# Main function
main() {
    check_railway_cli
    login_railway
    link_project
    set_env_vars
    show_variables
    
    echo ""
    print_success "Environment setup completed!"
    echo ""
    echo "Next steps:"
    echo "1. Deploy your application: ./deploy.sh"
    echo "2. Set up your Supabase database"
    echo "3. Import your restaurant data"
    echo ""
    echo "Note: You can always update variables later using:"
    echo "npx @railway/cli variables set VARIABLE_NAME=value"
}

# Run main function
main "$@"
