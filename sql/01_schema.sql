
CREATE DATABASE IF NOT EXISTS port_inspection_analytics
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE port_inspection_analytics;

CREATE TABLE IF NOT EXISTS dim_zone (
  bureau_code INT PRIMARY KEY,
  zone_name VARCHAR(80) NOT NULL
);
INSERT INTO dim_zone (bureau_code, zone_name) VALUES
(411,'Tanger Med'),(401,'Tanger'),(602,'Nador'),
(309,'Casaport'),(300,'Casa'),(301,'Casa Aéroport')
ON DUPLICATE KEY UPDATE zone_name=VALUES(zone_name);

CREATE TABLE IF NOT EXISTS dim_laboratory (
  laboratory_code VARCHAR(30) PRIMARY KEY
);
INSERT IGNORE INTO dim_laboratory VALUES
('ACLAB'),('CERIMME'),('CETEMCO'),('CETIEV'),('CMTC'),('CTIBA'),('CTPC'),
('CTTH'),('ESITH'),('LABOMETAL'),('LPEE'),('SGS'),('TEXAD'),('TTEC');

CREATE TABLE IF NOT EXISTS staging_records (
  staging_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  record_type ENUM('INSPECTION','MEC') NOT NULL,
  payload JSON NOT NULL,
  source_label VARCHAR(40) NOT NULL DEFAULT 'CLIENT_API',
  processing_status ENUM('PENDING','PROCESSED','ERROR') NOT NULL DEFAULT 'PENDING',
  error_message TEXT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  processed_at TIMESTAMP NULL,
  INDEX idx_staging_pending (processing_status, record_type, staging_id)
);

CREATE TABLE IF NOT EXISTS fact_inspections (
  inspection_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  dum_number VARCHAR(40) NOT NULL,
  bureau_code INT NOT NULL,
  sci_date DATE NULL,
  received_date DATE NULL,
  transitaire VARCHAR(160) NULL,
  product_1 VARCHAR(120) NULL,
  product_2 VARCHAR(120) NULL,
  product_3 VARCHAR(120) NULL,
  status VARCHAR(40) NULL,
  first_inspection_date DATE NULL,
  last_inspection_date DATE NULL,
  sampling VARCHAR(10) NULL,
  laboratory_1 VARCHAR(30) NULL,
  laboratory_2 VARCHAR(30) NULL,
  laboratory_3 VARCHAR(30) NULL,
  inspector VARCHAR(100) NULL,
  zone VARCHAR(80) NULL,
  comments TEXT NULL,
  source_label VARCHAR(40) NOT NULL,
  inserted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_inspection_dum (dum_number),
  INDEX idx_insp_sci (sci_date),
  INDEX idx_insp_zone (bureau_code),
  INDEX idx_insp_status (status),
  CONSTRAINT fk_insp_zone FOREIGN KEY (bureau_code) REFERENCES dim_zone(bureau_code)
);

CREATE TABLE IF NOT EXISTS fact_mec (
  mec_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  dum_number VARCHAR(40) NOT NULL,
  bureau_code INT NOT NULL,
  sci_date DATE NULL,
  received_date DATE NULL,
  transitaire VARCHAR(160) NULL,
  address VARCHAR(120) NULL,
  region VARCHAR(80) NULL,
  ops_status VARCHAR(40) NULL,
  operation_date DATE NULL,
  sampling VARCHAR(10) NULL,
  laboratory_1 VARCHAR(30) NULL,
  inspector VARCHAR(100) NULL,
  mec_done VARCHAR(10) NULL,
  pv_available VARCHAR(10) NULL,
  mci_agent VARCHAR(10) NULL,
  comments TEXT NULL,
  source_label VARCHAR(40) NOT NULL,
  inserted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_mec_dum (dum_number),
  INDEX idx_mec_date (sci_date),
  INDEX idx_mec_zone (bureau_code),
  CONSTRAINT fk_mec_zone FOREIGN KEY (bureau_code) REFERENCES dim_zone(bureau_code)
);

CREATE TABLE IF NOT EXISTS data_quality_log (
  quality_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  staging_id BIGINT NULL,
  record_type VARCHAR(20) NOT NULL,
  dum_number VARCHAR(40) NULL,
  field_name VARCHAR(80) NOT NULL,
  issue_code VARCHAR(50) NOT NULL,
  issue_detail VARCHAR(255) NULL,
  detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_quality_type (record_type, issue_code)
);

-- Tableau-ready views
CREATE OR REPLACE VIEW v_tableau_inspections AS
SELECT i.inspection_id, i.dum_number, i.sci_date, i.received_date,
       i.bureau_code, COALESCE(z.zone_name,i.zone,'Zone non renseignée') AS zone_name,
       i.transitaire, i.status, i.sampling, i.inspector,
       i.first_inspection_date, i.last_inspection_date,
       CASE WHEN i.first_inspection_date IS NOT NULL AND i.received_date IS NOT NULL
            THEN DATEDIFF(i.first_inspection_date,i.received_date) END AS delai_prise_en_charge_jours,
       CASE WHEN i.first_inspection_date IS NOT NULL AND i.sci_date IS NOT NULL
            THEN DATEDIFF(i.first_inspection_date,i.sci_date) END AS delai_sci_premiere_inspection_jours,
       i.product_1, i.product_2, i.product_3, i.source_label
FROM fact_inspections i LEFT JOIN dim_zone z ON z.bureau_code=i.bureau_code;

CREATE OR REPLACE VIEW v_tableau_produit_port AS
SELECT bureau_code, zone_name, product_name, COUNT(DISTINCT dum_number) AS nb_dossiers
FROM (
  SELECT i.dum_number,i.bureau_code,COALESCE(z.zone_name,i.zone,'Zone non renseignée') zone_name,i.product_1 product_name
  FROM fact_inspections i LEFT JOIN dim_zone z ON z.bureau_code=i.bureau_code
  WHERE i.product_1 IS NOT NULL
  UNION ALL
  SELECT i.dum_number,i.bureau_code,COALESCE(z.zone_name,i.zone,'Zone non renseignée'),i.product_2
  FROM fact_inspections i LEFT JOIN dim_zone z ON z.bureau_code=i.bureau_code
  WHERE i.product_2 IS NOT NULL
  UNION ALL
  SELECT i.dum_number,i.bureau_code,COALESCE(z.zone_name,i.zone,'Zone non renseignée'),i.product_3
  FROM fact_inspections i LEFT JOIN dim_zone z ON z.bureau_code=i.bureau_code
  WHERE i.product_3 IS NOT NULL
) p
GROUP BY bureau_code,zone_name,product_name;

CREATE OR REPLACE VIEW v_tableau_laboratoire AS
SELECT laboratory_name, COUNT(DISTINCT dum_number) AS nb_dossiers_preleves
FROM (
 SELECT dum_number,laboratory_1 laboratory_name FROM fact_inspections WHERE laboratory_1 IS NOT NULL
 UNION ALL
 SELECT dum_number,laboratory_2 FROM fact_inspections WHERE laboratory_2 IS NOT NULL
 UNION ALL
 SELECT dum_number,laboratory_3 FROM fact_inspections WHERE laboratory_3 IS NOT NULL
) l
GROUP BY laboratory_name;

CREATE OR REPLACE VIEW v_tableau_transitaire_produit AS
SELECT transitaire, product_name, COUNT(DISTINCT dum_number) AS nb_dossiers
FROM (
 SELECT dum_number,transitaire,product_1 product_name FROM fact_inspections WHERE product_1 IS NOT NULL
 UNION ALL
 SELECT dum_number,transitaire,product_2 FROM fact_inspections WHERE product_2 IS NOT NULL
 UNION ALL
 SELECT dum_number,transitaire,product_3 FROM fact_inspections WHERE product_3 IS NOT NULL
) t GROUP BY transitaire,product_name;

CREATE OR REPLACE VIEW v_tableau_inspecteur AS
SELECT inspector, zone_name, COUNT(*) AS nb_dossiers,
       SUM(status='Completed') AS nb_termines,
       SUM(sampling='Oui') AS nb_prelevements
FROM v_tableau_inspections
WHERE inspector IS NOT NULL
GROUP BY inspector,zone_name;

CREATE OR REPLACE VIEW v_tableau_mec AS
SELECT m.mec_id,m.dum_number,m.sci_date,m.received_date,m.operation_date,
       m.bureau_code,COALESCE(z.zone_name,m.region,'Zone non renseignée') zone_name,
       m.transitaire,m.ops_status,m.sampling,m.inspector,m.mec_done,m.pv_available,
       CASE WHEN m.operation_date IS NOT NULL AND m.received_date IS NOT NULL
            THEN DATEDIFF(m.operation_date,m.received_date) END AS delai_mec_jours
FROM fact_mec m LEFT JOIN dim_zone z ON z.bureau_code=m.bureau_code;
