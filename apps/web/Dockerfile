FROM node:22-alpine

WORKDIR /app
RUN corepack enable && corepack prepare pnpm@11.25.0 --activate

COPY pnpm-workspace.yaml package.json ./
COPY apps/web/package.json ./apps/web/
RUN pnpm install --no-frozen-lockfile

COPY apps/web ./apps/web
EXPOSE 5173
CMD ["pnpm", "--filter", "@blazeai/web", "dev", "--host", "0.0.0.0"]
