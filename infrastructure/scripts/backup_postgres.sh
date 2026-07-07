#!/bin/bash
set -eo pipefail

# ----------------------------------------------------
# PostgreSQL Automated Backup & Retention Script
# ----------------------------------------------------

DB_HOST=${DATABASE_HOST:-"localhost"}
DB_PORT=${DATABASE_PORT:-5432}
DB_USER=${DATABASE_USER:-"aisep_db_admin"}
DB_NAME=${DATABASE_NAME:-"aisep_prod"}
BACKUP_DIR="/var/backups/postgres"
S3_BUCKET="aisep-enterprise-backups/postgres"
RETENTION_DAYS=30

TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
FILENAME="postgres_${DB_NAME}_${TIMESTAMP}.sql.gz"
FILEPATH="${BACKUP_DIR}/${FILENAME}"

echo "Starting PostgreSQL backup for database: ${DB_NAME}..."
mkdir -p "${BACKUP_DIR}"

# Run pg_dump and compress output
pg_dump -h "${DB_HOST}" -p "${DB_PORT}" -U "${DB_USER}" -d "${DB_NAME}" | gzip > "${FILEPATH}"

# Verify file integrity
if [ ! -s "${FILEPATH}" ]; then
    echo "ERROR: Backup file is empty or missing. Terminating."
    exit 1
fi

# Calculate checksum
SHA256_CHECKSUM=$(sha256sum "${FILEPATH}" | awk '{print $1}')
echo "Backup successfully created. SHA256: ${SHA256_CHECKSUM}"

# Copy to S3 bucket (simulation/real execution depending on aws cli availability)
if command -v aws &> /dev/null; then
    echo "Uploading backup to AWS S3 bucket: ${S3_BUCKET}..."
    aws s3 cp "${FILEPATH}" "s3://${S3_BUCKET}/${FILENAME}" --metadata checksum="${SHA256_CHECKSUM}"
    echo "Upload completed."
else
    echo "WARNING: AWS CLI not detected. File saved locally at: ${FILEPATH}"
fi

# Apply retention policy: remove local backups older than RETENTION_DAYS
echo "Applying retention policies (evicting local backups older than ${RETENTION_DAYS} days)..."
find "${BACKUP_DIR}" -name "postgres_*.sql.gz" -type f -mtime +"${RETENTION_DAYS}" -delete
echo "Cleanup completed."
