/** In-portal notices. Keep KINDS in sync with notice_io.py. */
(function (root) {
  const KINDS = {
    "task.landed": {
      label: "New project",
      title: "{name}",
      detail: "Ready to Start · needs a person",
      mark: "new",
      audience: { roles: ["teamlead", "manager", "finance"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.assigned": {
      label: "On you",
      title: "{name}",
      detail: "Assigned to you",
      mark: "mine",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.revision": {
      label: "Need fixing",
      title: "{name}",
      detail: "Need Fixing",
      mark: "fix",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.comment": {
      label: "Note",
      title: "{name}",
      detail: "{preview}",
      mark: "note",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.mention": {
      label: "@ Ping",
      title: "{name}",
      detail: "{preview}",
      mark: "note",
      audience: { roles: [] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.tlcheck": {
      label: "TL Check",
      title: "{name}",
      detail: "Result in · waiting for TL Check",
      mark: "check",
      audience: { roles: ["teamlead"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.check": {
      label: "Check",
      title: "{name}",
      detail: "LP inbox · review the card",
      mark: "check",
      audience: { roles: ["manager", "finance"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.sequence": {
      label: "Sequence in",
      title: "{name}",
      detail: "Sequence ready · insert into HTML",
      mark: "done",
      audience: { roles: [] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.finalart": {
      label: "to DEV",
      title: "{name}",
      detail: "Legacy Final art · treated as to DEV",
      mark: "done",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.artready": {
      label: "to DEV",
      title: "{name}",
      detail: "to DEV · paste HTML on the card",
      mark: "done",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.preview": {
      label: "Preview · Client",
      title: "{name}",
      detail: "Preview · Client · waiting on reply",
      mark: "preview",
      audience: { assignee: true, roles: ["manager", "finance"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.finalize": {
      label: "Finalize · MD",
      title: "{name}",
      detail: "Finalize · MD · set WIP · MD and finish",
      mark: "finalize",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.handed": {
      label: "Send to LP",
      title: "{name}",
      detail: "{preview}",
      mark: "check",
      audience: { roles: ["manager", "finance"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.ready": {
      label: "Ready to send",
      title: "{name}",
      detail: "Ready to send · result link in",
      mark: "send",
      audience: { roles: ["manager", "finance"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.sent": {
      label: "Sent to client",
      title: "{name}",
      detail: "Client",
      mark: "",
      audience: { assignee: true, roles: ["teamlead"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.sfx": {
      label: "Add SFX",
      title: "{name}",
      detail: "Add SFX · sound on the playable",
      mark: "sfx",
      audience: { assignee: true },
      skipActor: true,
      channels: ["portal"],
    },
    "task.sfxin": {
      label: "SFX in",
      title: "{name}",
      detail: "SFX in · sound ready in Sounds — put into HTML",
      mark: "sfxin",
      audience: {},
      skipActor: true,
      channels: ["portal"],
    },
    "task.closed": {
      label: "Closed",
      title: "{name}",
      detail: "Client accepted · Closed",
      mark: "",
      audience: { assignee: true, roles: ["teamlead"] },
      skipActor: true,
      channels: ["portal"],
    },
    "task.wip": {
      label: "Back to WIP",
      title: "{name}",
      detail: "Back to WIP",
      mark: "fix",
      audience: { assignee: true, roles: ["teamlead", "manager", "finance"] },
      skipActor: true,
      channels: ["portal"],
    },
  };
  const KEEP = 400;
  const MARK_LABEL = { new: "New", mine: "On you", fix: "Fix", note: "Notes", check: "TL chk", send: "Send" };

  const now = () => new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
  const fill = (tpl, payload) =>
    String(tpl || "").replace(/\{(\w+)\}/g, (_, k) => String((payload || {})[k] ?? ""));
  const personName = (db, id) => (db.people || []).find((p) => p.id === id)?.name || "";

  function ensure(db) {
    if (!db.notices) {
      db.notices = [];
      db.noticeReads = db.noticeReads || {};
      bootstrap(db);
    }
    db.notices = db.notices || [];
    db.noticeReads = db.noticeReads || {};
    db.meta = db.meta || {};
    return db;
  }

  function resolveAudience(db, spec, task, actorId) {
    const rule = (spec && spec.audience) || {};
    const ids = [];
    const seen = new Set();
    const add = (pid) => {
      const id = String(pid || "").trim();
      if (!id || seen.has(id)) return;
      seen.add(id);
      ids.push(id);
    };
    const roles = new Set(rule.roles || []);
    // TL only on SuperPlay MGX — drop on Playables / Playtika.
    const dir = String(task?.direction || task?.department || "").toLowerCase();
    const playable = dir.includes("playable");
    const playtika =
      String(task?.clientId || "").toLowerCase() === "playtika" ||
      String(task?.name || "").toUpperCase().startsWith("SGH");
    if (roles.has("teamlead") && task && (playable || playtika)) roles.delete("teamlead");
    if (roles.size) {
      for (const p of db.people || []) if (roles.has(p.role)) add(p.id);
    }
    if (rule.assignee && task) {
      add(task.assigneeId);
      add(task.programmerId);
      add(task.motionId);
    }
    for (const pid of rule.person_ids || []) add(pid);
    return spec.skipActor ? ids.filter((id) => id !== actorId) : ids;
  }

  function emit(db, kind, opts = {}) {
    const spec = KINDS[kind];
    if (!spec) return null;
    ensure(db);
    const task = opts.task || {};
    const payload = { ...(opts.payload || {}) };
    if (payload.name == null) payload.name = task.name || "";
    if (payload.line == null) payload.line = task.line || "";
    if (payload.actorName == null) payload.actorName = personName(db, opts.actorId);
    if (payload.preview == null) payload.preview = "New note under the brief";
    let audience;
    if (opts.audienceIds) {
      const seen = new Set();
      audience = [];
      for (const raw of opts.audienceIds) {
        const id = String(raw || "").trim();
        if (!id || seen.has(id)) continue;
        seen.add(id);
        audience.push(id);
      }
      if (spec.skipActor) audience = audience.filter((id) => id !== (opts.actorId || ""));
    } else {
      audience = resolveAudience(db, spec, task, opts.actorId || "");
    }
    if (!audience.length) return null;
    db.meta.noticeSeq = (Number(db.meta.noticeSeq) || 0) + 1;
    const notice = {
      id: `n-${db.meta.noticeSeq}`,
      at: opts.at || now(),
      kind,
      actorId: opts.actorId || "",
      taskId: task.id || "",
      audience,
      payload,
      channels: spec.channels ? spec.channels.slice() : ["portal"],
    };
    db.notices.unshift(notice);
    db.notices = db.notices.slice(0, KEEP);
    return notice;
  }

  function forPerson(db, personId, unreadOnly, opts) {
    if (!personId) return [];
    const reads = (db.noticeReads || {})[personId] || {};
    const clientId = opts && opts.clientId ? String(opts.clientId) : "";
    const taskOf = opts && typeof opts.taskClient === "function" ? opts.taskClient : null;
    return (db.notices || []).filter((n) => {
      if (!(n.audience || []).includes(personId)) return false;
      if (unreadOnly && reads[n.id]) return false;
      if (clientId && taskOf && n.taskId) {
        const cid = taskOf(n.taskId);
        if (cid && cid !== clientId) return false;
      }
      return true;
    });
  }

  function rowMark(db, personId, taskId) {
    for (const n of forPerson(db, personId, true)) {
      if (n.taskId !== taskId) continue;
      const mark = (KINDS[n.kind] || {}).mark;
      if (mark) return mark;
    }
    return "";
  }

  function ack(db, personId, opts = {}) {
    if (!personId) return 0;
    ensure(db);
    const allMine = Boolean(opts.allMine);
    const ids = opts.ids;
    const taskId = opts.taskId;
    const kinds = opts.kinds;
    if (!allMine && !ids && !taskId) return 0;
    const wanted = ids ? new Set(ids) : null;
    const kindSet = kinds ? new Set(kinds) : null;
    const reads = (db.noticeReads[personId] = db.noticeReads[personId] || {});
    const stamp = now();
    let n = 0;
    for (const notice of db.notices || []) {
      if (!(notice.audience || []).includes(personId) || reads[notice.id]) continue;
      if (wanted && !wanted.has(notice.id)) continue;
      if (taskId && notice.taskId !== taskId) continue;
      if (kindSet && !kindSet.has(notice.kind)) continue;
      reads[notice.id] = stamp;
      n += 1;
    }
    return n;
  }

  function onLanded(db, task, actorId, at) {
    return emit(db, "task.landed", { actorId, task, at });
  }

  function onTaskChange(db, task, before, actorId) {
    const prev = before || {};
    const oldA = prev.assigneeId || "";
    const newA = task.assigneeId || "";
    const oldS = prev.studioStatus;
    const newS = task.studioStatus;
    if (newA && newA !== oldA) {
      emit(db, "task.assigned", { actorId, task, payload: { from: oldA, to: newA } });
      ack(db, actorId, { taskId: task.id, kinds: ["task.landed"] });
    }
    const oldP = prev.programmerId || "";
    const newP = task.programmerId || "";
    if (newP && newP !== oldP) {
      emit(db, "task.assigned", { actorId, task, payload: { from: oldP, to: newP } });
    }
    const oldM = prev.motionId || "";
    const newM = task.motionId || "";
    if (newM && newM !== oldM) {
      emit(db, "task.assigned", { actorId, task, payload: { from: oldM, to: newM } });
    }
    if (newS && newS !== oldS) {
      if (newS === "revision") emit(db, "task.revision", { actorId, task });
      if (newS === "tlcheck") emit(db, "task.tlcheck", { actorId, task });
      if (newS === "check") {
        const mdHand =
          task.motionId &&
          task.motionId === actorId &&
          task.playableHtml &&
          !prev.sequenceReady;
        if (mdHand) {
          emit(db, "task.sequence", {
            actorId,
            task,
            audienceIds: task.programmerId ? [task.programmerId] : undefined,
          });
        } else {
          emit(db, "task.check", { actorId, task });
        }
      }
      if (newS === "artready") emit(db, "task.artready", { actorId, task, audienceIds: [task.programmerId] });
      if (newS === "done") {
        emit(db, "task.ready", { actorId, task });
        ack(db, actorId, { taskId: task.id, kinds: ["task.revision", "task.assigned", "task.tlcheck", "task.check"] });
      }
      if (newS === "approve") {
        emit(db, "task.sent", { actorId, task });
        ack(db, actorId, { taskId: task.id, kinds: ["task.ready", "task.check", "task.preview", "task.sfx"] });
      }
      if (newS === "sfx") {
        emit(db, "task.sfx", { actorId, task });
        ack(db, actorId, { taskId: task.id, kinds: ["task.sent", "task.ready", "task.check"] });
      }
      if (newS === "preview") {
        emit(db, "task.preview", { actorId, task });
        ack(db, actorId, { taskId: task.id, kinds: ["task.ready"] });
      }
      if (newS === "finalize") {
        emit(db, "task.finalize", { actorId, task });
        ack(db, actorId, { taskId: task.id, kinds: ["task.preview"] });
      }
      if (newS === "closed") {
        emit(db, "task.closed", { actorId, task });
        ack(db, actorId, { taskId: task.id, kinds: ["task.sent", "task.ready", "task.sfx"] });
      }
      if (newS === "wip" && ["tlcheck", "done", "approve", "check", "artready", "clientart", "sfx"].includes(oldS)) {
        emit(db, "task.wip", { actorId, task });
      }
    }
  }

  function bootstrap(db) {
    let n = 0;
    for (const task of db.tasks || []) {
      const activity = task.activity || [];
      const at = activity.length ? activity[activity.length - 1].at : undefined;
      if (task.studioStatus === "new" && !task.assigneeId) {
        if (onLanded(db, task, "", at)) n += 1;
      } else if (task.studioStatus === "done" && String(task.resultUrl || "").trim()) {
        if (emit(db, "task.ready", { task, at })) n += 1;
      } else if (task.studioStatus === "revision" && task.assigneeId) {
        if (emit(db, "task.revision", { task, at })) n += 1;
      }
    }
    return n;
  }

  function whenOf(at) {
    const d = new Date(at);
    if (!at || Number.isNaN(d.getTime())) return "";
    return (
      d.toLocaleString("en-GB", {
        timeZone: "Europe/Kyiv",
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false,
      }) + " Kyiv"
    );
  }
  function titleOf(notice) {
    const spec = KINDS[notice.kind] || {};
    return fill(spec.title, notice.payload) || spec.label || notice.kind;
  }
  function detailOf(notice) {
    const spec = KINDS[notice.kind] || {};
    const bits = [];
    if (notice.payload?.actorName) bits.push(notice.payload.actorName);
    bits.push(fill(spec.detail, notice.payload));
    const when = whenOf(notice.at);
    if (when) bits.push(when);
    return bits.filter(Boolean).join(" · ");
  }
  function labelOf(kind, notice) {
    const fromPayload = notice && notice.payload && notice.payload.actionLabel;
    if (fromPayload) return String(fromPayload);
    return (KINDS[kind] || {}).label || kind;
  }

  root.LGNotices = {
    KINDS,
    MARK_LABEL,
    ensure,
    emit,
    forPerson,
    rowMark,
    ack,
    onLanded,
    onTaskChange,
    bootstrap,
    titleOf,
    detailOf,
    whenOf,
    labelOf,
    fill,
  };
})(window);
