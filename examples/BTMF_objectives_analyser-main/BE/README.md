# Setup

1. Install Python 3.10 and Azure CLI

2. Uncomment the dotenv code at the top of the app.py

3. pip install -r requirements && python app.py or use VS code run

# Deployment

docker buildx build --platform linux/amd64 -t <registry>
docker push <registry>