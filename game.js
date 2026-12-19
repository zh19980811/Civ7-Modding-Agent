const log = (message) => console.warn("__RUN__ " + message);
log("GAME_SCRIPT");
let n = 0;
function check() {
  try {
    if (Date.now() > __EXPIRE__ + 180000 || ++n > 80) return;
    if (typeof Game === "undefined" || !GameInfo.Ages.lookup(Game.age)) {
      setTimeout(check, 500);
      return;
    }
    const seed = Configuration.getGame().gameSeed;
    const age = GameInfo.Ages.lookup(Game.age).AgeType;
    log("WORLD " + seed + " " + age + " " + Game.turn);
    if (seed != __SEED__ || age !== "__AGE__") return;
    for (const name of __TYPES__) {
      const key = name;
      const c = GameInfo.Constructibles.lookup(key);
      const select = (table, col, fn) => {
        const a = [];
        table.forEach((r) => {
          if (r[col] === key) a.push(fn(r));
        });
        return a.sort();
      };
      try {
        const result = {
          name,
          age: c?.Age ?? null,
          cost: c?.Cost ?? null,
          wonder: !!GameInfo.Wonders.lookup(key),
          mods: select(
            GameInfo.ConstructibleModifiers,
            "ConstructibleType",
            (r) => r.ModifierId,
          ),
          unlock: select(
            GameInfo.ProgressionTreeNodeUnlocks,
            "TargetType",
            (r) => r.ProgressionTreeNodeType,
          ),
          yields: select(
            GameInfo.Constructible_YieldChanges,
            "ConstructibleType",
            (r) => [r.YieldType, r.YieldChange],
          ),
        };
        log("ROW " + JSON.stringify(result));
      } catch (e) {
        log("ERROR " + key + " " + e);
      }
    }
    log("CHECKED");
    setTimeout(() => {
      if (Configuration.getGame().gameSeed == __SEED__ && Game.turn <= 1) {
        log("EXIT");
        engine.call("exitToDesktop");
      }
    }, 12000);
  } catch (e) {
    log("ERROR " + e);
  }
}
setTimeout(check, 1800);
