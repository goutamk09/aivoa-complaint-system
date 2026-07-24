# --- Build stage: compile the Vite/React app ---
FROM node:22-slim AS build
WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .

# Vite env vars are baked in at build time. Default assumes docker-compose publishes
# the backend on localhost:8000 to the host, since it's the *browser* (running on the
# host, not inside the Docker network) that calls this URL — not the frontend container.
ARG VITE_API_BASE_URL=http://localhost:8000
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

# --- Serve stage: static files via nginx ---
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
