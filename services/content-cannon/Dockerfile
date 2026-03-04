# =============================================================================
# Content Cannon — Multi-stage Docker Build
# =============================================================================
# Stage 1: Build the wheel and install dependencies
# Stage 2: Minimal runtime with Playwright browsers
# =============================================================================

# ---------------------------------------------------------------------------
# Stage 1 — Builder
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS builder

LABEL stage="builder"

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

COPY pyproject.toml README.md ./
COPY src/ src/

RUN pip install --no-cache-dir hatch && \
    hatch build -t wheel && \
    pip install --no-cache-dir --prefix=/install dist/*.whl

# ---------------------------------------------------------------------------
# Stage 2 — Runtime
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

LABEL maintainer="Content Cannon Contributors"
LABEL version="0.1.0"
LABEL description="Cross-platform content distribution from your terminal"

# Install only the runtime libraries Playwright needs
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libnss3 \
        libnspr4 \
        libatk1.0-0 \
        libatk-bridge2.0-0 \
        libcups2 \
        libdrm2 \
        libdbus-1-3 \
        libxkbcommon0 \
        libatspi2.0-0 \
        libxcomposite1 \
        libxdamage1 \
        libxfixes3 \
        libxrandr2 \
        libgbm1 \
        libpango-1.0-0 \
        libcairo2 \
        libasound2 \
        libwayland-client0 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from the builder stage
COPY --from=builder /install/lib /usr/local/lib
COPY --from=builder /install/bin /usr/local/bin

# Install Playwright browsers (chromium only to keep image small)
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
RUN playwright install chromium && \
    playwright install-deps chromium 2>/dev/null || true

# Create non-root user
RUN groupadd --gid 1000 cannon && \
    useradd --uid 1000 --gid cannon --create-home --shell /bin/bash cannon

# Create config directory with correct ownership
RUN mkdir -p /home/cannon/.content-cannon && \
    chown -R cannon:cannon /home/cannon/.content-cannon

USER cannon
WORKDIR /home/cannon

ENTRYPOINT ["content-cannon"]
