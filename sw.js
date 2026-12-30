self.addEventListener("push", function(event) {
  let data = { title: "eanAPP · Alerta AD", body: "Nueva alerta meteorológica." };
  if (event.data) {
    try {
      data = event.data.json();
    } catch (e) {
      data.body = event.data.text();
    }
  }

  const options = {
    body: data.body,
    icon: "icono.png",
    badge: "icono.png",
    data: { url: "./mapa_alertas_ad.html" }
  };

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});

self.addEventListener("notificationclick", function(event) {
  event.notification.close();
  event.waitUntil(
    clients.openWindow(event.notification.data.url || "./mapa_alertas_ad.html")
  );
});
