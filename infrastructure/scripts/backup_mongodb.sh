#!/bin/bash
set -eo pipefail

# ----------------------------------------------------
# MongoDB Automated Backup & Retention Script
# ----------------------------------------------------

MONGO_HOST=${MONGO_HOST:-"localhost"}
MONGO_PORT=${MONGO_PORT:-27017}
DB_NAME=${MONGO_DB_NAME:-"aisep_prod_telemetry"}
BACKUP_DIR="/var/backups/mongodb"
S3_BUCKET="aisep-enterprise-backups/mongodb"
RETENTION_DAYS=30

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
FILENAME="mongodb_${DB_NAME}_${TIMESTAMP}.tar.gz"
FILEPATH="${BACKUP_DIR}/${FILENAME}"

echo "Starting MongoDB backup for database: ${DB_NAME}..."
mkdir -p "${BACKUP_DIR}"

# Run mongodump to temporary directory, archive and compress
mongodump --host "${MONGO_HOST}" --port "${MONGO_PORT}" --db "${DB_NAME}" --archive | gzip > "${FILEPATH}"

# Verify file integrity
if [ ! -s "${FILEPATH}" ]; then
    echo "ERROR: Backup file is empty or missing. Terminating."
    exit 1
fi

# Calculate checksum
SHA256_CHECKSUM=$(sha256sum "${FILEPATH}" | awk '{print $1}')
echo "Backup successfully created. SHA256: ${SHA256_CHECKSUM}"

# Copy to S3 bucket
if command -v aws &> /dev/null; then
    echo "Uploading backup to AWS S3 bucket: ${S3_BUCKET}..."
    aws s3 cp "${FILEPATH}" "s3://${S3_BUCKET}/${FILENAME}" --metadata checksum="${SHA256_CHECKSUM}"
    echo "Upload completed."
else
    echo "WARNING: AWS CLI not detected. File saved locally at: ${FILEPATH}"
fi

# Apply retention policy
echo "Applying retention policies (evicting local backups older than ${RETENTION_DAYS} days)..."
find "${BACKUP_DIR}" -name "mongodb_*.tar.gz" -type f -mtime +"${RETENTION_DAYS}" -delete
echo "Cleanup completed."
