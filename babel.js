const log = (s) => console.warn("__RUN__ " + s);
const mine = () => Configuration.getGame().gameSeed == __SEED__;
const key = "WONDER_ZH_BABEL";
let pid = 0,
  done = false,
  sent = false,
  tag = null,
  last = "",
  started = false;
function finish() {
  if (!mine() || done) return;
  done = true;
  log("EXIT");
  engine.call("exitToDesktop");
}
function sample(why) {
  if (done || !mine()) return;
  try {
    const p = Players.get(pid),
      c = p.Cities.getCapital(),
      w = GameInfo.Constructibles.lookup(key);
    const units = p.Units.getUnits()
      .filter((u) => !u.isDead)
      .map((u) => GameInfo.Units.lookup(u.type)?.UnitType);
    const state = JSON.stringify({
      turn: Game.turn,
      pid,
      cap: p.Stats.settlementCap,
      city: c?.id,
      units,
      cost: w?.Cost,
      locked: w?.RequiresUnlock,
      auto: Autoplay.isActive,
    });
    if (state !== last || why === "WONDER") {
      log("STATE " + why + " " + state);
      last = state;
    }
    if (!c || sent || !started || why === "TurnEnd") return;
    const args = { ConstructibleType: w.$index };
    const q = Game.CityOperations.canStartQuery(
      c.id,
      CityOperationTypes.BUILD,
      CityQueryType.Constructible,
    ).find((a) => a.index === w.$index);
    const b = Game.CityOperations.canStart(
      c.id,
      CityOperationTypes.BUILD,
      args,
      true,
    );
    log("QUERY " + w.$index + " " + JSON.stringify(q)?.slice(0, 400));
    log("OPTIONS " + JSON.stringify(b)?.slice(0, 350));
    const plot =
      b.Plots?.[0] ??
      b.ExpandUrbanPlots?.[0] ??
      q?.result?.Plots?.[0] ??
      q?.result?.ExpandUrbanPlots?.[0];
    if (plot != null) {
      const loc = GameplayMap.getLocationFromIndex(plot);
      args.X = loc.x;
      args.Y = loc.y;
      if (
        Game.CityOperations.canStart(
          c.id,
          CityOperationTypes.BUILD,
          args,
          false,
        ).Success
      ) {
        sent = true;
        Game.CityOperations.sendRequest(c.id, CityOperationTypes.BUILD, args);
        log("BUILD " + JSON.stringify(args));
        return;
      }
    }
    if (!b.Success && Game.turn < 3) return;
    sent = true;
    tag = Players.AI.get(pid)?.requestConstructible(
      Database.makeHash(key).valueOf(),
      c.id,
      c.location,
      1e5,
    );
    log("AI " + tag);
  } catch (e) {
    log("ERROR " + why + " " + e);
  }
}
function init() {
  if (!mine() || Date.now() > __EXPIRE__ || Game.turn !== 1) return;
  setTimeout(finish, 42000);
  try {
    pid = GameContext.localPlayerID;
    if (!Players.isValid(pid)) pid = 0;
    log("READY " + pid + " " + UI.getGameLoadingState());
    engine.on("WonderCompleted", (d) => {
      log(
        "EVENT " +
          d.constructibleType +
          " " +
          d.constructible?.owner +
          " " +
          GameInfo.Constructibles.lookup(d.constructibleType)
            ?.ConstructibleType,
      );
      sample("WONDER");
      if (
        GameInfo.Constructibles.lookup(d.constructibleType)
          ?.ConstructibleType === key &&
        d.constructible?.owner === pid
      )
        setTimeout(finish, 1800);
    });
    for (const e of [
      "TurnBegin",
      "TurnEnd",
      "PlayerTurnActivated",
      "UnitAddedToMap",
    ])
      engine.on(e, () => sample(e));
    sample("PRE");
    if (UI.getGameLoadingState() === UIGameLoadingState.WaitingForUIReady)
      UI.notifyUIReady();
    setTimeout(() => {
      if (!mine() || done) return;
      try {
        const u = Players.get(pid).Units.getUnits()[0];
        const op = "UNITOPERATION_FOUND_CITY";
        if (u && Game.UnitOperations.canStart(u.id, op, {}, false).Success) {
          Game.UnitOperations.sendRequest(u.id, op, {});
          log("FOUNDED");
        }
      } catch (e) {
        log("FOUNDER_ERR " + e);
      }
    }, 1000);
    setTimeout(() => {
      if (mine() && !done) {
        started = true;
        sample("MANUAL");
      }
    }, 3000);
    setTimeout(() => {
      if (!mine() || done) return;
      try {
        started = true;
        engine.on("AutoplayEnded", () => setTimeout(finish, 2500));
        Autoplay.setTurns(12);
        Autoplay.setReturnAsPlayer(pid);
        Autoplay.setObserveAsPlayer(pid);
        Autoplay.setActive(true);
        log("PLAY " + Autoplay.isActive);
      } catch (e) {
        log("PLAY_ERR " + e);
      }
      let j = 0;
      function tick() {
        if (done || !mine()) return;
        sample("TICK");
        if (++j < 60) setTimeout(tick, 900);
      }
      tick();
    }, 5000);
  } catch (e) {
    log("INIT_ERR " + e);
  }
}
setTimeout(init, 4000);
