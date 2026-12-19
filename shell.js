const qa = "__RUN__";
const log = (message) => console.warn(qa + " " + message);
log("SHELL " + Date.now() + " __EXPIRE__");
let tries = 0,
  launched = false;
function launch() {
  try {
    if (Date.now() > __EXPIRE__ || ++tries > 80 || launched) return;
    if (!UI.isInShell()) {
      if (tries === 10) log("WAIT");
      setTimeout(launch, 500);
      return;
    }
    launched = true;
    const rev = GameSetup.currentRevision;
    Configuration.editGame().reset();
    Configuration.editGame().setStartAgeType("__AGE__");
    Configuration.editGame().setGameSeed(__SEED__);
    log("CONFIG " + rev + " " + Configuration.getGame().gameSeed);
    let ticks = 0;
    const host = () => {
      if (++ticks > 100) {
        log("SETUP_TIMEOUT");
        return;
      }
      if (GameSetup.currentRevision === rev) {
        setTimeout(host, 100);
        return;
      }
      if (!UI.isInShell() || Configuration.getGame().gameSeed != __SEED__)
        return;
      log("HOST " + Network.hostGame(ServerType.SERVER_TYPE_NONE));
    };
    setTimeout(host, 1500);
  } catch (e) {
    log("ERROR " + e);
  }
}
let elapsed = 0;
function boot(dt) {
  elapsed += dt;
  if (elapsed < 6) return;
  engine.off("UpdateFrame", boot);
  log("BOOT " + UI.isInShell());
  launch();
}
engine.on("UpdateFrame", boot);
setTimeout(launch, 11000);
