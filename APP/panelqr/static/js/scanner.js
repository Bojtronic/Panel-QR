(() => {
  const startButton = document.querySelector("#start-scan");
  const stopButton = document.querySelector("#stop-scan");
  const imageInput = document.querySelector("#qr-image");
  const preview = document.querySelector("#scanner-preview");
  const video = document.querySelector("#qr-video");
  const status = document.querySelector("#scanner-status");
  const searchForm = document.querySelector("#panel-search");
  const searchInput = document.querySelector("#q");

  if (!startButton || !preview || !video || !status || !searchForm || !searchInput) return;

  const report = (message) => { status.textContent = message; };
  const QrScanner = window.QrScanner;
  let scanner;
  let scanning = false;

  const useResult = (value) => {
    const result = value.trim();
    try {
      const url = new URL(result, window.location.href);
      const match = url.pathname.match(/^\/panel\/([^/]+)\/?$/);
      if (match) {
        const code = decodeURIComponent(match[1]);
        if (/^[A-Za-z0-9._-]{1,128}$/.test(code)) {
          window.location.assign(`/panel/${encodeURIComponent(code)}`);
          return;
        }
      }
    } catch {
      // The decoded value may be a panel code rather than a URL.
    }

    if (/^[A-Za-z0-9._-]{1,128}$/.test(result)) {
      window.location.assign(`/panel/${encodeURIComponent(result)}`);
      return;
    }

    searchInput.value = result;
    searchForm.requestSubmit();
  };

  const stopCamera = () => {
    scanning = false;
    scanner?.stop();
    preview.hidden = true;
    stopButton.hidden = true;
    startButton.hidden = false;
  };

  startButton.addEventListener("click", async () => {
    if (!window.isSecureContext) {
      report("Para usar la cámara, abre Panel QR mediante HTTPS. En el mismo dispositivo también funciona en localhost.");
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      report("Este navegador no permite acceso a la cámara en esta página. Usa HTTPS o prueba con la imagen QR.");
      return;
    }
    if (!QrScanner) {
      report("No se pudo cargar el lector QR. Recarga la página e inténtalo de nuevo.");
      return;
    }

    try {
      scanner ??= new QrScanner(
        video,
        (result) => {
          if (!scanning) return;
          stopCamera();
          useResult(result.data);
        },
        {
          preferredCamera: "environment",
          maxScansPerSecond: 10,
          returnDetailedScanResult: true,
        },
      );
      scanning = true;
      preview.hidden = false;
      startButton.hidden = true;
      stopButton.hidden = false;
      report("Apunta la cámara al código QR y alinéalo dentro del marco.");
      await scanner.start();
    } catch (error) {
      stopCamera();
      if (error?.name === "NotAllowedError" || error?.name === "PermissionDeniedError") {
        report("No se concedió permiso para usar la cámara. Habilítalo en el navegador e inténtalo de nuevo.");
      } else if (error?.name === "NotFoundError" || error?.name === "DevicesNotFoundError") {
        report("No se encontró una cámara disponible en este dispositivo.");
      } else {
        report("No se pudo iniciar la cámara. Verifica los permisos del navegador e inténtalo de nuevo.");
      }
    }
  });

  stopButton.addEventListener("click", () => {
    stopCamera();
    report("Escaneo detenido.");
  });

  imageInput?.addEventListener("change", async () => {
    const file = imageInput.files?.[0];
    if (!file) return;
    if (!QrScanner) {
      report("No se pudo cargar el lector QR. Recarga la página e inténtalo de nuevo.");
      imageInput.value = "";
      return;
    }

    stopCamera();
    try {
      report("Leyendo la imagen QR…");
      let result;
      const previousSetting = QrScanner._disableBarcodeDetector;
      QrScanner._disableBarcodeDetector = true;
      try {
        result = await QrScanner.scanImage(file, {
          returnDetailedScanResult: true,
          alsoTryWithoutScanRegion: true,
        });
      } catch (workerError) {
        if (!("BarcodeDetector" in window)) throw workerError;
        report("Probando el lector integrado del navegador…");
        QrScanner._disableBarcodeDetector = false;
        try {
          result = await QrScanner.scanImage(file, {
            returnDetailedScanResult: true,
            alsoTryWithoutScanRegion: true,
          });
        } finally {
          QrScanner._disableBarcodeDetector = previousSetting;
        }
      } finally {
        QrScanner._disableBarcodeDetector = previousSetting;
      }
      useResult(result.data);
    } catch (error) {
      console.error("No se pudo leer la imagen QR:", error);
      if (/no qr code found/i.test(String(error))) {
        report("No se detectó un QR en la imagen. Prueba con una imagen más nítida, mejor iluminada y con el código completo visible.");
      } else {
        const detail = error instanceof Error ? ` (${error.message})` : "";
        report(`No se pudo procesar la imagen QR${detail}. Prueba con una imagen PNG, JPEG o WebP.`);
      }
    } finally {
      imageInput.value = "";
    }
  });

  window.addEventListener("pagehide", stopCamera);
})();
