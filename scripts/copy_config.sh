#!/bin/bash
set -e

BACKUP="$HOME/Documents/GeoSuiteBackups"
TODAY=$(date +%Y_%m_%d)

# Optional: verify external drive is actually mounted before running
if [ ! -d "/Volumes/Mike EXT" ]; then
  echo "Error: External drive '/Volumes/Mike EXT' is not mounted."
  exit 1
fi

# Ensure date-stamped target directories exist
mkdir -p "$BACKUP/map_data/config/$TODAY"
mkdir -p "$BACKUP/map_raster/config/$TODAY"

echo "Creating config snapshot for $TODAY..."

rsync -av \
  "/Volumes/Mike EXT/map_data/config/" \
  "$BACKUP/map_data/config/$TODAY/"

rsync -av \
  "/Volumes/Mike EXT/map_rasters/US/config/" \
  "$BACKUP/map_raster/config/$TODAY/"

echo "Backup completed: $BACKUP/map_raster/config/$TODAY"