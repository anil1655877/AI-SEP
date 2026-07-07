FROM nginx:1.25-alpine

# Set up directories and permissions to run Nginx as a non-root user
RUN mkdir -p /var/cache/nginx /var/run /var/log/nginx && \
    chown -R nginx:nginx /var/cache/nginx /var/run /var/log/nginx

COPY nginx.conf /etc/nginx/nginx.conf
RUN chown nginx:nginx /etc/nginx/nginx.conf

# Setup volume mount points for SSL certificates
RUN mkdir -p /etc/nginx/certs && chown -R nginx:nginx /etc/nginx/certs
VOLUME ["/etc/nginx/certs"]

USER nginx

EXPOSE 8080 8443

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD nginx -t || exit 1

STOPSIGNAL SIGTERM

CMD ["nginx", "-g", "daemon off;"]
