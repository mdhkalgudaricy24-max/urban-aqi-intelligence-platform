-- db/init.sql

-- Enable PostGIS extension for geospatial queries
CREATE EXTENSION IF NOT EXISTS postgis;

-- Enable topology for advanced spatial routing/boundaries if needed
CREATE EXTENSION IF NOT EXISTS postgis_topology;