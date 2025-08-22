# UK Restaurants Data Platform - Background Workers

This repository contains the background workers for the UK Restaurants Data Platform.

## Overview

The workers handle:
- **Crawl Worker**: Crawls restaurant URLs and fetches raw data
- **Process Worker**: Processes raw data and extracts restaurant information

## Deployment

This service is deployed on Railway and runs continuously to process restaurant data.

## Configuration

The workers use the same environment variables as the main application:
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `DATABASE_URL`
- `SECRET_KEY`

## Monitoring

Workers log their activity and can be monitored through Railway's logging interface.
