# Daily API

[Daily React arayüzü](https://github.com/muratmehmetcukur/to-do-app) için FastAPI ve SQLite tabanlı kişisel görev servisi. Tek liste kullanır. Kimlik doğrulaması yoktur. Compose yalnızca bu bilgisayarın 8000 portunu dinler.

## Kurulum

Docker ve Compose çalışırken aşağıdaki komutları kullan. Özel depo için GitHub erişimi gerekir.

```sh
git clone https://github.com/muratmehmetcukur/to-do-api.git
cd to-do-api
docker compose up -d --build
docker compose logs api
```

[Swagger UI](http://127.0.0.1:8000/docs) üzerinden istekleri deneyebilirsin. SQLite Python ile gelir. İlk açılışta tablo otomatik oluşur. Veriler bilgisayardaki `data/tasks.sqlite3` dosyasına yazılır. `docker compose down` servisi durdurur ve dosyayı korur. Yedek almak için servisi durdurup dosyayı kopyala. Veritabanı Git’e dahil edilmez.

Colima kullanıyorsan önce `colima start` çalıştır. Compose ayrı kurulduysa komutlarda `docker compose` yerine `docker-compose` kullanabilirsin.

Docker olmadan geliştirme için Python 3.11+ önerilir. Aynı portta yalnızca bir servis çalıştır.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --reload
```

## İstekler

| Yöntem ve yol | Sonuç |
| --- | --- |
| GET /api/tasks | Kimlik sırasıyla tüm görevler, 200 |
| POST /api/tasks | Görevi oluşturur ve kimliğiyle döner, 201 |
| PUT /api/tasks/{id} | Görevin tamamını değiştirir, 200 |
| DELETE /api/tasks/{id} | Görevi siler, 204 |

POST ve PUT için örnek gövde

```json
{"text":"Raporu gönder","completed":false,"dueDate":"2026-12-15T17:00:00+03:00"}
```

PUT sırasında gönderilmeyen completed ve dueDate alanları sırasıyla false ve null olur. Olmayan kimlik 404, boş metin veya saat dilimsiz tarih 422 döndürür.

Servis açıkken `python3 smoke.py` ile ekleme, listeleme, güncelleme, silme ve doğrulamayı dene. Test geçici bir görev oluşturup siler. Vite üzerinden aynı kontrol için `python3 smoke.py http://localhost:5173` çalıştır.

## tasks tablosunu nasıl tasarladım?

| Alan | SQLite türü | Gerekçe |
| --- | --- | --- |
| id | INTEGER PRIMARY KEY AUTOINCREMENT | Aynı isimli iki görev olabilir. SQLite her satıra benzersiz sayı verir. AUTOINCREMENT silinen kimliğin yeni görevde kullanılmasını önler. |
| text | TEXT NOT NULL | Görev açıklaması değişken uzunlukta Unicode metindir. “007” yazılırsa baştaki sıfırlar da anlamlıdır. API kenar boşluklarını temizler ve boş metni reddeder. |
| completed | INTEGER NOT NULL DEFAULT 0 | İki durum var. SQLite ayrı bir Boolean depolama türü sunmaz. CHECK yalnızca 0 ve 1 kabul eder. Python ve JSON tarafında false ve true kullanılır. |
| due_at | TEXT, NULL olabilir | SQLite özel tarih türü sunmaz. API saat dilimini doğrular ve zamanı UTC’ye çevirip ISO 8601 biçiminde yazar. NULL son tarih seçilmediğini belirtir. |

**Neden saat dilimi gerekli?** İstanbul’da 17.00 olarak girilen örnek veritabanında 14.00 UTC olur. Tarayıcı bunu kullanıcının yerel saatine çevirir. Böylece farklı cihazlarda aynı an korunur.

**Neden gecikme ve yüzde için sütun yok?** Saat ilerlediğinde görev değişmeden gecikebilir. Arayüz son tarih ve tamamlanma durumundan gecikmeyi, tamamlanan sayısı ve toplamdan yüzdeyi hesaplar. Böylece aynı bilgi iki yerde tutulmaz.

**Neden tek tablo?** Uygulamada tek kullanıcının bağımsız görevleri var. Birden fazla kullanıcıya geçilirse sahiplik için users tablosu, tasks.user_id dış anahtarı ve erişim kontrolü gerekir. SQLite yerel kullanımda ayrı sunucu gerektirmez. Eşzamanlı yazma yükü artarsa PostgreSQL değerlendirilebilir.
