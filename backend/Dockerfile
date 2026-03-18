# Build stage
FROM golang:1.24-alpine AS builder

WORKDIR /app

# Install git if needed for dependencies
RUN apk add --no-cache git

# Copy dependency files and download
COPY go.mod go.sum ./
RUN go mod download

# Copy source code
COPY . .

# Build the Go app statically
# CGO_ENABLED=0 ensures a static binary, crucial for minimal scratch image
RUN CGO_ENABLED=0 GOOS=linux go build -a -installsuffix cgo -o wsserver .

# Final minimal stage
FROM scratch

WORKDIR /app

# Copy the static binary from builder
COPY --from=builder /app/wsserver /app/wsserver

# Expose port
EXPOSE 8080

# Run the server
ENTRYPOINT ["/app/wsserver"]
