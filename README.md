# Intelligent Distributed Rate Limiter

A production-style API Gateway that combines **distributed rate limiting**, **Redis**, and **intelligent traffic analysis** to detect abnormal request behavior in real time.

The project provides a complete monitoring dashboard for observing gateway health, request usage, rate-limit state, and traffic risk.

---

## Overview

The Intelligent Distributed Rate Limiter sits between clients and a backend API.

Every incoming request passes through the gateway, where the system:

1. Identifies the client.
2. Checks the distributed rate limit using Redis.
3. Records the request for traffic analysis.
4. Calculates a traffic risk score.
5. Detects abnormal request bursts.
6. Forwards permitted requests to the backend.
7. Returns rate-limit information to the client.
8. Displays the current system state through the dashboard.

---

## Architecture

```text
                         CLIENT
                           |
                           v
                +----------------------+
                |     WEB DASHBOARD     |
                |      :5500            |
                +----------+-----------+
                           |
                           v
                +----------------------+
                |      API GATEWAY      |
                |       FastAPI         |
                |        :8000          |
                +----------+-----------+
                           |
              +------------+------------+
              |                         |
              v                         v
     +----------------+       +----------------------+
     |     REDIS      |       |  TRAFFIC DETECTOR    |
     |      :6379     |       |  Risk & Burst        |
     |                |       |  Analysis            |
     +----------------+       +----------------------+
              |
              |
              v
       +----------------+
       |    BACKEND     |
       |    FastAPI     |
       |     :8001      |
       +----------------+