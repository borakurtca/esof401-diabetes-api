# Rapor rehberi (Türkçe not, repoya koyma istersen sil)

Rapor İngilizce yazılacak, 10–15 sayfa, dosya adı: `Ad_Soyad_OgrenciNo_ESOF401_Final.docx`.
İlk sayfa hocanın verdiği cover page (ad, numara, bölüm dolu).

## Bölümler (puanlama sırasıyla)

1. **Introduction** – proje ne yapıyor, repo linki, seçilen araçlar tablosu
2. **Application** (10 puan) – endpoint'ler, model (Logistic Regression, accuracy ~0.71, AUC ~0.81),
   JSON log örneği, testlerin listesi
3. **Architecture diagram** – `docs/architecture.png` + 1 paragraf akış açıklaması
4. **Tool configuration** (45 puan) – her araç için ayrı alt başlık:
   - Docker: `Dockerfile` (multi-stage, model build sırasında eğitiliyor, non-root user, HEALTHCHECK),
     `docker-compose.yml` (servisler, network, volume, env)
   - GitHub Actions: `ci.yml` (trigger, 3 job, `needs`, artifact, quality gate, GHCR, GITHUB_TOKEN)
   - Prometheus + Grafana: `prometheus.yml` (scrape_interval, target app:8000), `alert_rules.yml`,
     provisioning dosyaları, dashboard panelleri ve PromQL sorguları
   - Loki (bonus): `config.alloy` (discovery → relabel → source.docker → process json → write)
   Önemli satırları **kendi cümlelerinle** açıkla. Hoca sözlü sorabilir.
5. **End-to-end demonstration** (15 puan) – ekran görüntüleri (aşağıdaki liste)
6. **Why these tools** (5 puan) – her aşama için 2–3 cümle:
   Docker vs Podman, GitHub Actions vs Jenkins, Prometheus/Grafana vs (başka monitoring), Loki vs ELK/Graylog
7. **Problems and lessons learned** – kurulumda gerçekten yaşadığın sorunları yaz
8. **AI assistance** – AI'dan nerede yardım aldığını kısaca belirt (hoca istiyor)
9. (Grup ise) **Team division of work** – kim ne yaptı, roller, herkesin konuya hâkimiyeti

## Ekran görüntüsü listesi (adın/numaran görünsün)

- [ ] GitHub Actions: yeşil çalışma, 3 job (build → test → package)
- [ ] Test job'unun detayı (8 passed)
- [ ] GHCR'de push edilmiş image (repo → Packages)
- [ ] `docker compose ps` çıktısı (app "healthy")
- [ ] Swagger `/docs` ekranında bir `/predict` isteği ve cevabı
- [ ] Prometheus → Status → Targets (diabetes-api UP)
- [ ] Prometheus → Alerts (HighErrorRate firing olabilir, traffic sırasında)
- [ ] Grafana dashboard (başlıkta adın + numaran), trafik sonrası dolu paneller
- [ ] Grafana Explore → Loki: `{service="app", level="ERROR"}` sorgusu
- [ ] Log detayında `student_id` alanı
- [ ] `/simulate/slow` sonrası latency grafiğindeki sıçrama
