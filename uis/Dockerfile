FROM node:22-alpine
WORKDIR /uis
COPY dev/package*.json website/
RUN npm ci --prefix website --no-audit --no-fund
COPY dev/package*.json backoffice/
RUN npm ci --prefix backoffice --no-audit --no-fund
COPY dev/ website/
COPY dev/ backoffice/
COPY start.sh .
RUN chmod +x start.sh
EXPOSE 3000 3001
CMD ["./start.sh"]
