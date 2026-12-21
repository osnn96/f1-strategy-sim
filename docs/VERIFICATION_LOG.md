# VERIFICATION_LOG.md — Sprint 0/1 Doğrulama Takip Tablosu

Sprint 1 başında canlı doğrulama ile kapatılacak ve o zamana kadar koda tahmin olarak yazılmayacak tüm maddeler:

| ID | Kategori | Doğrulanacak Madde | Etkilediği Config Anahtarı | Durum | Doğrulama Yöntemi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **V-01** | FIA 2026 | Kesin maksimum başlangıç yakıt/enerji eşdeğeri (`M_0` aralığı) ve tur başına yakıt tüketim aralığı | `regulation.fuel_start_kg_range`, `regulation.m_burn_kg_per_lap_range` | `OPEN` | 2026 FIA Technical & Sporting Regulations PDF |
| **V-02** | FIA 2026 | 2026 kesin grid araç sayısı (`M`) ve puan tablosu (en hızlı tur bonusu var mı?) | `regulation.grid_size`, `regulation.points_table` | `OPEN` | 2026 FIA Sporting Regulations |
| **V-03** | FIA 2026 | Kuru zemin zorunlu hamur kuralı ve aktif aero / geçiş-override mekaniğinin etkisi | `regulation.min_dry_compounds`, `track.overtake_override_delta_s` | `OPEN` | 2026 FIA Sporting/Technical Regulations + Sprint 1 telemetry |
| **V-04** | Pirelli 2026 | 2026 kuru zemin hamur adları/sayısı (C1–C5/C6?) ve yapısal değişiklikler | `regulation.allowed_dry_compounds` | `OPEN` | Pirelli 2026 resmi hafta sonu tahsisleri |
| **V-05** | OpenF1 API | Aralık 2026 ücretsiz katman erişim sınırları (hangi yıllar ücretsiz, 2026 post-session açık mı, rate limit) | `data_sources.openf1.*` | `OPEN` | Canlı `GET` smoke probe (Sprint 1 başı) |
| **V-06** | OpenF1 API | `pit_duration` alanının durma süresi mi yoksa toplam pit yolu süresi mi olduğu | `data_sources.openf1.pit_duration_semantics` | `OPEN` | FastF1 `PitInTime/PitOutTime` farkıyla 1 yarış çapraz kontrolü |
| **V-07** | OpenF1 API | `intervals` alanında `"+1 LAP"` / `null` / String edge case biçimleri | `data/adapters/openf1.py` parser | `OPEN` | 2023+ örnek yarış payload fixture'ı |
| **V-08** | FastF1 | Güncel sürüm uyumluluğu ve 2026 sezon oturum şemasında (`IsAccurate`, `TrackStatus`, `Deleted`) değişiklik olup olmadığı | `pyproject.toml`, `data/adapters/fastf1.py` | `OPEN` | 2025 + 2026 birer yarış indirme smoke testi |