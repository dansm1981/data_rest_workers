# Environment Variables Setup Guide

## 🚀 Quick Setup

Run the automated setup script:
```bash
./setup_railway_vars.sh
```

## 📋 Required Environment Variables

### 1. SUPABASE_URL
- **Description**: Your Supabase project URL
- **Example**: `https://your-project.supabase.co`
- **Where to find**: Supabase Dashboard → Settings → API → Project URL

### 2. SUPABASE_KEY  
- **Description**: Your Supabase service role key
- **Example**: `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...`
- **Where to find**: Supabase Dashboard → Settings → API → service_role key
- **⚠️ Important**: Use the `service_role` key, not the `anon` key

### 3. DATABASE_URL
- **Description**: Your PostgreSQL database connection string
- **Example**: `postgresql://postgres:[password]@[host]:5432/postgres`
- **Where to find**: 
  - Supabase Dashboard → Settings → Database → Connection string
  - Or use: `postgresql://postgres.[project-ref]:[password]@aws-0-[region].pooler.supabase.com:6543/postgres`

### 4. SECRET_KEY
- **Description**: Secret key for JWT tokens and encryption
- **Example**: `a1b2c3d4e5f6...` (64 character hex string)
- **Generate**: `openssl rand -hex 32`

## 🔧 Manual Setup in Railway

1. **Go to Railway Dashboard**
   - Visit [railway.app](https://railway.app)
   - Select your project

2. **Navigate to Variables**
   - Click on your service
   - Go to "Variables" tab

3. **Add Variables**
   - Click "New Variable"
   - Add each variable with exact names:
     - `SUPABASE_URL`
     - `SUPABASE_KEY` 
     - `DATABASE_URL`
     - `SECRET_KEY`

## 🛠️ Using Railway CLI

```bash
# Set variables one by one
npx @railway/cli variables set "SUPABASE_URL" "https://your-project.supabase.co"
npx @railway/cli variables set "SUPABASE_KEY" "your-service-role-key"
npx @railway/cli variables set "DATABASE_URL" "postgresql://..."
npx @railway/cli variables set "SECRET_KEY" "your-secret-key"

# View current variables
npx @railway/cli variables list
```

## 🔍 Troubleshooting

### "Field required" Error
If you see validation errors like:
```
pydantic_core.ValidationError: 4 validation errors for Settings
supabase_url  Field required
```

**Solution**: Make sure all required variables are set in Railway.

### "Invalid URL" Error
If DATABASE_URL is invalid:
- Check the connection string format
- Ensure password is URL-encoded
- Verify the host and port are correct

### "Authentication failed" Error
If SUPABASE_KEY is wrong:
- Use the `service_role` key, not `anon` key
- Check for extra spaces or characters
- Verify the key is from the correct project

## 📊 Optional Variables

These variables have defaults but can be customized:

| Variable | Default | Description |
|----------|---------|-------------|
| `DEBUG` | `false` | Enable debug mode |
| `REDIS_URL` | `redis://localhost:6379` | Redis connection for background tasks |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG, INFO, WARNING, ERROR) |
| `CRAWL_DELAY_MS` | `1000` | Delay between web requests (milliseconds) |
| `MAX_CONCURRENT_CRAWLS` | `5` | Maximum concurrent web crawls |

## 🚀 Next Steps

After setting up environment variables:

1. **Deploy the application**:
   ```bash
   npx @railway/cli up
   ```

2. **Check the deployment**:
   ```bash
   npx @railway/cli logs
   ```

3. **Test the health endpoint**:
   ```bash
   curl https://your-app.railway.app/health
   ```

## 🔐 Security Notes

- Never commit environment variables to git
- Use Railway's built-in variable management
- Rotate keys regularly
- Use service role keys only in backend services
- Keep your SECRET_KEY secure and unique per environment
