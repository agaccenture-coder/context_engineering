# Setup

1. Install node.js and npm

2. npm install && npm run dev or use VS code run

# Deployment

docker buildx build --platform linux/amd64 -t <registry>
docker push <registry>
