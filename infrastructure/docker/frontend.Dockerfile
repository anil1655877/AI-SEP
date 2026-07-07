# Stage 1: Build React application
FROM node:20-alpine AS builder

WORKDIR /build

COPY package.json package-lock.json* ./

RUN npm ci

COPY . .

RUN npm run build

# Stage 2: Serve using Nginx
FROM nginx:1.25-alpine AS runner

# Configure custom Nginx to run as non-root user
RUN mkdir -p /var/cache/nginx /var/run /var/log/nginx && \
    chown -R nginx:nginx /var/cache/nginx /var/run /var/log/nginx

# Copy build assets
COPY --from=builder /build/dist /usr/share/nginx/html

# Custom nginx configuration exposing port 8080 (since 80 is privileged)
COPY nginx.conf /etc/nginx/conf.d/default.conf
RUN chown nginx:nginx /etc/nginx/conf.d/default.conf

USER nginx

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -qO- http://localhost:8080/ || exit 1

STOPSIGNAL SIGTERM

CMD ["nginx", "-g", "daemon off;"]
