<?php
// NAFASS -- read-only export of the application records behind the fuzzy-context inputs.
// Uses only SELECT statements inside a READ ONLY transaction. It writes de-identified CSV files:
// no user id, name, e-mail, phone, free text, image, IP address or exact second is exported.
// Usage: php export_records_readonly.php <output_dir> <path/to/backend/config/database.php>
// database.php is the NAFASS application's connection file; it must define db() returning a PDO.
require $argv[2] ?? (__DIR__ . '/../../backend/config/database.php');
$out = rtrim($argv[1] ?? '.', '/');
@mkdir($out, 0777, true);
$pdo = db();
$pdo->exec('SET SESSION TRANSACTION READ ONLY');
$pdo->beginTransaction();

function dump(PDO $pdo, string $sql, string $file, array $header): void {
    $f = fopen($file, 'w');
    fputcsv($f, $header);
    foreach ($pdo->query($sql)->fetchAll(PDO::FETCH_NUM) as $row) fputcsv($f, $row);
    fclose($f);
}

dump($pdo, "SELECT id, name, city_key FROM zones ORDER BY id",
     "$out/zones.csv", ['zone_id', 'zone_name', 'zone_key']);

dump($pdo, "SELECT zone_id, DATE_FORMAT(reported_at, '%Y-%m-%d %H:00'), symptom, severity
            FROM symptoms ORDER BY reported_at, id",
     "$out/symptoms_raw.csv", ['zone_id', 'reported_hour', 'symptom_label', 'severity']);

dump($pdo, "SELECT zone_id, DATE_FORMAT(reported_at, '%Y-%m-%d %H:00'), category
            FROM reports ORDER BY reported_at, id",
     "$out/reports_raw.csv", ['zone_id', 'reported_hour', 'category']);

dump($pdo, "SELECT zone_id, DATE_FORMAT(created_at, '%Y-%m-%d %H:00'), type, severity
            FROM alerts ORDER BY created_at, id",
     "$out/alerts_raw.csv", ['zone_id', 'created_hour', 'alert_type', 'severity']);

// Vulnerability profiles are released only as zone-level counts (no row per person).
dump($pdo, "SELECT u.zone_id, DATE(p.updated_at) <= '2026-10-01' AS before_cutoff, COUNT(*),
                   SUM(p.has_asthma), SUM(p.has_heart_disease), SUM(p.has_allergy),
                   SUM(p.is_pregnant), SUM(p.is_child), SUM(p.is_elderly)
            FROM fragile_profiles p LEFT JOIN users u ON u.id = p.user_id
            GROUP BY u.zone_id, before_cutoff ORDER BY u.zone_id, before_cutoff",
     "$out/profiles_by_zone_raw.csv",
     ['zone_id', 'before_cutoff', 'n_profiles', 'n_asthma', 'n_heart_disease', 'n_allergy',
      'n_pregnant', 'n_child', 'n_elderly']);

$pdo->rollBack();
echo "read-only export written to $out\n";
