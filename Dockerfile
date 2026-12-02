FROM ctfd/ctfd:3.8.1

# Switch to root temporarily for installations
USER root

# Install additional dependencies with pinned versions
RUN pip install --no-cache-dir \
    requests==2.31.0 \
    APScheduler==3.10.4 \
    PyJWT==2.8.0 \
    PyYAML==6.0.2

# Copy custom plugins
COPY --chown=ctfd:ctfd plugins/ /opt/CTFd/CTFd/plugins/

# Set working directory
WORKDIR /opt/CTFd
ENV PYTHONPATH=/opt/CTFd

COPY scripts/validate_env.py scripts/create_api_token.py /opt/ace/

# Switch back to ctfd user (non-root)
USER ctfd

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthcheck', timeout=5)" || exit 1

# Use default CTFd entrypoint
