const { app, BrowserWindow } = require("electron");
const start = Date.now();
app
  .whenReady()
  .then(async () => {
    const test = process.argv.includes("--measure");
    const win = new BrowserWindow({
      show: !test,
      width: 1366,
      height: 850,
      webPreferences: {
        sandbox: true,
        contextIsolation: true,
        nodeIntegration: false,
      },
    });
    win.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    win.webContents.on("will-navigate", (e) => e.preventDefault());
    await win.loadURL("http://127.0.0.1:8765/");
    if (test) {
      const ready = await win.webContents
        .executeJavaScript(`new Promise(resolve=>{
   const start=performance.now()
   const id=setInterval(()=>{const n=document.querySelectorAll('tbody tr').length
   if(n||performance.now()-start>10000){clearInterval(id);resolve(n)}},50)
  })`);
      const loadMs = Date.now() - start;
      setTimeout(() => {
        const memory = app
          .getAppMetrics()
          .reduce((sum, p) => sum + p.memory.workingSetSize, 0);
        console.log(JSON.stringify({ loadMs, rows: ready, rssKiB: memory }));
        app.exit(ready ? 0 : 1);
      }, 60000);
    }
  })
  .catch((e) => {
    console.error(e);
    app.exit(1);
  });
app.on("window-all-closed", () => app.quit());
