# Environment Variables Setup Guide

This guide explains exactly where and how to set up environment variables for your UK Restaurants Data Platform.

## 🔐 Where to Set Environment Variables

### **Production (Railway) - RECOMMENDED**
- Set variables in **Railway Dashboard** or via **Railway CLI**
- Variables are encrypted and secure
- Automatically available to your deployed application

### **Development (Local)**
- Use `backend/.env` file for local development
- **NEVER commit this file to Git** (it's already in .gitignore)
- Only for testing and development

## 📋 Required Environment Variables

### **Essential (Must Have)**

| Variable | Description | Example |
|----------|-------------|---------|
| `SUPABASE_URL` | Your Supabase project URL | `https://your-project.supabase.co` |
| `SUPABASE_KEY` | Your Supabase service role key | `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...` |
| `DATABASE_URL` | Your Supabase database URL | `postgresql://postgres:password@host:port/database` |
| `SECRET_KEY` | Secret key for JWT tokens | `your-secret-key-here` |

### **Optional (Have Defaults)**

| Variable | Default | Description |
|----------|---------|-------------|
| `DEBUG` | `false` | Enable debug mode |
| `LOG_LEVEL` | `INFO` | Logging level |
| `REDIS_URL` | `redis://localhost:6379` | Redis connection URL |
| `CRAWL_DELAY_MS` | `1000` | Delay between web crawls |
| `MAX_CONCURRENT_CRAWLS` | `5` | Max concurrent crawls |
| `USER_AGENT` | `UK-Restaurants-Data-Platform/1.0` | User agent for web requests |

## 🚀 Quick Setup Methods

### **Method 1: Automated Script (Easiest)**

```bash
# Run the automated setup script
./setup_env.sh
```

This script will:
- Check Railway CLI availability
- Login to Railway
- Link your project
- Prompt you for required values
- Set all variables automatically

### **Method 2: Railway CLI Manual**

```bash
# Login to Railway
npx @railway/cli login

# Link your project
npx @railway/cli link

# Set variables one by one
npx @railway/cli variables set SUPABASE_URL=https://your-project.supabase.co
npx @railway/cli variables set SUPABASE_KEY=your-service-key
npx @railway/cli variables set DATABASE_URL=your-database-url
npx @railway/cli variables set SECRET_KEY=your-secret-key
```

### **Method 3: Railway Dashboard**

1. Go to [railway.app](https://railway.app)
2. Select your project
3. Go to **Variables** tab
4. Add each variable manually

## 🔑 Getting Your Supabase Credentials

### **Step 1: Create Supabase Project**

1. Go to [supabase.com](https://supabase.com)
2. Sign in or create account
3. Click **New Project**
4. Choose organization and name your project
5. Set database password
6. Choose region (UK recommended)
7. Click **Create new project**

### **Step 2: Get API Credentials**

1. In your Supabase project, go to **Settings** → **API**
2. Copy these values:

**Project URL:**
```
https://your-project-id.supabase.co
```

**Service Role Key:**
```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InlvdXItcHJvamVjdC1pZCIsInJvbGUiOiJzZXJ2aWNlX3JvbGUiLCJpYXQiOjE2MzQ1NjI0MDAsImV4cCI6MTk1MDEzODQwMH0.your-key-here
```

**Database URL:**
```
postgresql://postgres:[YOUR-PASSWORD]@db.your-project-id.supabase.co:5432/postgres
```

### **Step 3: Generate Secret Key**

```bash
# Generate a secure secret key
openssl rand -hex 32
```

Or use any secure random string (at least 32 characters).

## 📝 Setting Variables Step by Step

### **Using the Automated Script**

```bash
# 1. Make sure you're in the project directory
cd /path/to/your/project

# 2. Run the setup script
./setup_env.sh

# 3. Follow the prompts to enter your values
```

### **Manual Setup**

```bash
# 1. Login to Railway
npx @railway/cli login

# 2. Link your project (if not already linked)
npx @railway/cli link

# 3. Set required variables
npx @railway/cli variables set SUPABASE_URL="https://your-project.supabase.co"
npx @railway/cli variables set SUPABASE_KEY="your-service-key-here"
npx @railway/cli variables set DATABASE_URL="postgresql://postgres:password@host:port/database"
npx @railway/cli variables set SECRET_KEY="your-secret-key-here"

# 4. Set optional variables (or let them use defaults)
npx @railway/cli variables set DEBUG="false"
npx @railway/cli variables set LOG_LEVEL="INFO"
npx @railway/cli variables set CRAWL_DELAY_MS="1000"
```

## 🔍 Verifying Your Setup

### **Check Current Variables**

```bash
# View all variables
npx @railway/cli variables

# View specific variable
npx @railway/cli variables get SUPABASE_URL
```

### **Test Database Connection**

After deployment, test your database connection:

```bash
# Test the health endpoint
curl https://your-app.railway.app/health

# Test detailed health
curl https://your-app.railway.app/health/detailed
```

## 🛠️ Troubleshooting

### **Common Issues**

1. **"Invalid Supabase URL"**
   - Make sure you're using the Project URL, not the API URL
   - Format: `https://your-project-id.supabase.co`

2. **"Invalid Service Key"**
   - Use the **Service Role Key**, not the **anon key**
   - Service Role Key starts with `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`

3. **"Database Connection Failed"**
   - Check your DATABASE_URL format
   - Make sure your Supabase project is active
   - Verify the password in the URL

4. **"Railway CLI not found"**
   ```bash
   # Use npx instead
   npx @railway/cli --version
   ```

### **Updating Variables**

```bash
# Update existing variable
npx @railway/cli variables set VARIABLE_NAME=new_value

# Remove variable
npx @railway/cli variables unset VARIABLE_NAME

# View all variables
npx @railway/cli variables
```

## 🔒 Security Best Practices

1. **Never commit .env files to Git**
   - The `.env` file is already in `.gitignore`
   - Use Railway's secure variable storage

2. **Use strong secret keys**
   - Generate random 32+ character strings
   - Don't reuse keys across projects

3. **Rotate keys regularly**
   - Update your Supabase service key periodically
   - Monitor for any security issues

4. **Limit access**
   - Only give necessary permissions to team members
   - Use different keys for different environments

## 📚 Next Steps

After setting up environment variables:

1. **Deploy your application:**
   ```bash
   ./deploy.sh
   ```

2. **Set up your database:**
   ```bash
   python backend/scripts/setup_supabase.py
   ```

3. **Import your restaurant data:**
   ```bash
   python scripts/import_restaurants.py your_data.csv
   ```

4. **Start background workers:**
   ```bash
   python backend/scripts/deploy_workers.py --worker all
   ```

## 📞 Support

If you encounter issues:

1. Check the [Railway Documentation](https://docs.railway.app)
2. Check the [Supabase Documentation](https://supabase.com/docs)
3. Review the logs: `npx @railway/cli logs`
4. Test your variables: `npx @railway/cli variables`
