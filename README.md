# Minnow

A lightweight job scheduler and cluster management system.

## Overview

Minnow is a distributed job scheduler designed for managing computational workloads across a cluster of nodes. It provides a REST API for job submission, node management, and resource allocation.

## Features

- **Job Management**: Submit, monitor, and cancel jobs
- **Node Management**: Register and monitor cluster nodes
- **Resource Allocation**: CPU, memory, and GPU resource management
- **Partition Support**: Organize nodes into partitions with different policies
- **REST API**: HTTP-based API for all operations
- **CLI Tools**: Command-line interface for job management

## Architecture

- **Controller**: Central API server managing jobs and nodes
- **Agent**: Node-side agent for resource reporting and job execution
- **Database**: SQLite-based storage for persistence
- **CLI**: Command-line tools for user interaction

## Installation

```bash
# Install in development mode
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Usage

### Starting the Controller

```bash
# Start the API server
python -m src.controller.api
```

### Using the CLI

```bash
# Submit a job
mnjobs submit --name "my-job" --cpus 4 --mem-mb 8192 --cmd "python train.py"

# List jobs
mnjobs list

# Cancel a job
mnjobs cancel <job-id>
```

### API Endpoints

- `GET /healthz` - Health check
- `GET /api/v1/jobs` - List jobs
- `POST /api/v1/jobs` - Submit job
- `GET /api/v1/nodes` - List nodes
- `POST /api/v1/nodes/heartbeat` - Node heartbeat

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src
```

### Project Structure

```
src/
├── agent/          # Node agent code
├── cli/            # Command-line interface
├── controller/     # API server and routes
└── core/           # Core models and database
```

## Configuration

Configuration files are located in the `configs/` directory:

- `cluster.yaml` - Cluster-wide settings
- `partitions.yaml` - Partition definitions
