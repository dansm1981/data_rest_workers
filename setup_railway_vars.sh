#!/bin/bash

echo "🚀 Setting up Railway Environment Variables"
echo "=========================================="
echo ""

# Check if logged in
if ! npx @railway/cli whoami > /dev/null 2>&1; then
    echo "❌ Not logged in to Railway. Please run:"
    echo "   npx @railway/cli login --browserless"
    echo ""
    exit 1
fi

echo "✅ Logged in to Railway"
echo ""

echo "📋 Required Environment Variables:"
echo "=================================="
echo ""
echo "1. SUPABASE_URL - Your Supabase project URL"
echo "   Example: https://your-project.supabase.co"
echo ""
echo "2. SUPABASE_KEY - Your Supabase service role key"
echo "   Get this from: Supabase Dashboard → Settings → API → service_role key"
echo ""
echo "3. DATABASE_URL - Your PostgreSQL database URL"
echo "   This is usually the same as SUPABASE_URL but with /postgresql"
echo "   Example: postgresql://postgres:[password]@[host]:5432/postgres"
echo ""
echo "4. SECRET_KEY - A secret key for JWT tokens"
echo "   Generate with: openssl rand -hex 32"
echo ""

echo "🔧 Setting up variables in Railway..."
echo ""

# Generate a secret key if needed
SECRET_KEY=$(openssl rand -hex 32)
echo "Generated SECRET_KEY: $SECRET_KEY"
echo ""

echo "Please provide the following values:"
echo ""

read -p "Enter your SUPABASE_URL: " SUPABASE_URL
read -p "Enter your SUPABASE_KEY: " SUPABASE_KEY
read -p "Enter your DATABASE_URL: " DATABASE_URL

echo ""
echo "Setting variables in Railway..."

# Set the variables
npx @railway/cli variables set "SUPABASE_URL" "$SUPABASE_URL"
npx @railway/cli variables set "SUPABASE_KEY" "$SUPABASE_KEY"
npx @railway/cli variables set "DATABASE_URL" "$DATABASE_URL"
npx @railway/cli variables set "SECRET_KEY" "$SECRET_KEY"

echo ""
echo "✅ Environment variables set successfully!"
echo ""
echo "🚀 You can now deploy your application:"
echo "   npx @railway/cli up"
echo ""
echo "📊 View your variables in Railway Dashboard:"
echo "   Railway → Your Service → Variables"
