# Deployment Guide - UK Restaurants Data Platform

This guide will walk you through deploying the UK Restaurants Data Platform to Railway.

## Prerequisites

1. **Railway Account**: Sign up at [railway.app](https://railway.app)
2. **Railway CLI**: Install the Railway CLI
   ```bash
   npm install -g @railway/cli
   ```
3. **Supabase Project**: Create a Supabase project and get your credentials
4. **Git Repository**: Ensure your code is in a Git repository

## Quick Deployment

### 1. Automated Deployment

Use the provided deployment script for a fully automated deployment:

```bash
# Make the script executable (if not already)
chmod +x deploy.sh

# Run the deployment script
./deploy.sh
```

The script will:
- Check prerequisites
- Set up environment variables
- Deploy to Railway
- Run post-deployment checks

### 2. Manual Deployment

If you prefer manual deployment, follow these steps:

#### Step 1: Set up Environment Variables

```bash
# Copy the environment template
cp backend/env.example backend/.env

# Edit the file with your actual credentials
nano backend/.env
```

Required environment variables:
```bash
# Supabase Configuration
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_service_key_here
DATABASE_URL=your_supabase_database_url_here

# Security
SECRET_KEY=your_secret_key_here

# Optional configurations
REDIS_URL=your_redis_url_here
AWS_ACCESS_KEY_ID=your_aws_key_here
AWS_SECRET_ACCESS_KEY=your_aws_secret_here
S3_BUCKET=your_s3_bucket_here
```

#### Step 2: Login to Railway

```bash
railway login
```

#### Step 3: Initialize Railway Project

```bash
# Link to existing project or create new one
railway link

# Or create a new project
railway init
```

#### Step 4: Set Environment Variables in Railway

```bash
# Set variables from your .env file
railway variables set SUPABASE_URL=your_supabase_url
railway variables set SUPABASE_KEY=your_supabase_key
railway variables set DATABASE_URL=your_database_url
railway variables set SECRET_KEY=your_secret_key
# ... add all other variables
```

#### Step 5: Deploy

```bash
# Navigate to backend directory
cd backend

# Deploy to Railway
railway up
```

## Post-Deployment Setup

### 1. Set up Database Schema

After deployment, you need to set up your Supabase database:

```bash
# Run the database setup script
python scripts/setup_database.py
```

This will:
- Create the database schema
- Seed booking providers
- Seed taxonomies
- Set up refresh policies

### 2. Import Restaurant Data

Import your 60k restaurant dataset:

```bash
# Import from CSV
python scripts/import_restaurants.py your_restaurants.csv --source-hint "legacy_csv"

# Or use the API endpoint
curl -X POST "https://your-app.railway.app/api/v1/venues/import" \
  -H "Content-Type: application/json" \
  -d @restaurants.json
```

### 3. Start Background Workers

Deploy the background workers for data processing:

```bash
# Create a new Railway service for workers
railway service create workers

# Deploy workers
railway up --service workers
```

Or run workers locally for development:

```bash
# Run all workers
python backend/scripts/deploy_workers.py --worker all

# Run specific workers
python backend/scripts/deploy_workers.py --worker crawl
python backend/scripts/deploy_workers.py --worker process
```

## Configuration Options

### Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `SUPABASE_URL` | Yes | Your Supabase project URL | - |
| `SUPABASE_KEY` | Yes | Your Supabase service key | - |
| `DATABASE_URL` | Yes | Your Supabase database URL | - |
| `SECRET_KEY` | Yes | Secret key for JWT tokens | - |
| `REDIS_URL` | No | Redis connection URL | `redis://localhost:6379` |
| `DEBUG` | No | Enable debug mode | `false` |
| `LOG_LEVEL` | No | Logging level | `INFO` |
| `CRAWL_DELAY_MS` | No | Delay between crawls | `1000` |
| `MAX_CONCURRENT_CRAWLS` | No | Max concurrent crawls | `5` |

### Railway Configuration

The deployment uses the following Railway configuration:

- **Builder**: Dockerfile
- **Health Check**: `/health` endpoint
- **Restart Policy**: On failure
- **Replicas**: 1 (can be scaled up)

## Monitoring and Logs

### View Logs

```bash
# View application logs
railway logs

# View specific service logs
railway logs --service workers

# Follow logs in real-time
railway logs --follow
```

### Health Monitoring

The application provides health endpoints:

- **Health Check**: `https://your-app.railway.app/health`
- **Detailed Health**: `https://your-app.railway.app/health/detailed`

### API Documentation

- **Swagger UI**: `https://your-app.railway.app/docs`
- **ReDoc**: `https://your-app.railway.app/redoc`
- **OpenAPI JSON**: `https://your-app.railway.app/openapi.json`

## Scaling

### Horizontal Scaling

Scale your application horizontally:

```bash
# Scale to multiple replicas
railway scale 3

# Scale specific service
railway scale --service workers 2
```

### Vertical Scaling

Railway automatically handles vertical scaling based on your usage.

## Troubleshooting

### Common Issues

1. **Environment Variables Not Set**
   ```bash
   # Check current variables
   railway variables
   
   # Set missing variables
   railway variables set VARIABLE_NAME=value
   ```

2. **Database Connection Issues**
   - Verify Supabase credentials
   - Check database URL format
   - Ensure database is accessible

3. **Build Failures**
   ```bash
   # Check build logs
   railway logs --build
   
   # Rebuild
   railway up --build
   ```

4. **Health Check Failures**
   - Check application logs
   - Verify database connectivity
   - Check environment variables

### Debug Mode

Enable debug mode for more detailed logs:

```bash
railway variables set DEBUG=true
railway variables set LOG_LEVEL=DEBUG
railway up
```

## Security Considerations

1. **Environment Variables**: Never commit sensitive data to Git
2. **API Keys**: Use Railway's secure variable storage
3. **Database Access**: Use Supabase's Row Level Security (RLS)
4. **Rate Limiting**: Configure appropriate rate limits
5. **CORS**: Configure allowed origins properly

## Backup and Recovery

### Database Backups

Supabase provides automatic backups, but you can also:

```bash
# Export data
railway run python scripts/export_data.py

# Import data
railway run python scripts/import_restaurants.py
```

### Application Backups

Railway automatically handles application backups and rollbacks:

```bash
# List deployments
railway deployments

# Rollback to previous deployment
railway rollback
```

## Cost Optimization

1. **Use Railway's Free Tier**: 500 hours/month free
2. **Scale Down When Not in Use**: Scale to 0 replicas
3. **Optimize Database Queries**: Use proper indexes
4. **Monitor Usage**: Check Railway dashboard regularly

## Support

For issues with:

- **Railway**: Check [Railway Documentation](https://docs.railway.app)
- **Supabase**: Check [Supabase Documentation](https://supabase.com/docs)
- **Application**: Check the logs and this documentation

## Next Steps

After successful deployment:

1. **Test the API**: Use the provided endpoints
2. **Import Data**: Load your restaurant dataset
3. **Monitor Performance**: Check logs and metrics
4. **Set up Monitoring**: Configure alerts and dashboards
5. **Scale as Needed**: Adjust resources based on usage
