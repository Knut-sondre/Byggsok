FROM node:22-slim AS builder

WORKDIR /app/server
COPY server/package.json server/package-lock.json ./
RUN npm ci
COPY server/tsconfig.json ./
COPY server/src ./src
RUN npx tsc

FROM node:22-slim

WORKDIR /app
COPY --from=builder /app/server/dist ./server/dist
COPY --from=builder /app/server/node_modules ./server/node_modules
COPY data ./data

ENV PORT=3000
ENV BYGGSOK_DATA_DIR=/app/data
EXPOSE 3000

CMD ["node", "server/dist/index.js"]
