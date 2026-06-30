(() => {
  const $ = (id) => document.getElementById(id);

  const apiBase = () => $("apiBase").value.replace(/\/$/, "");
  const authMode = () => $("authMode").value;

  function headers() {
    const h = { Accept: "application/json" };
    if (authMode() === "jwt") {
      const t = $("jwtToken").value.trim();
      if (t) h.Authorization = t.startsWith("Bearer ") ? t : `Bearer ${t}`;
    }
    return h;
  }

  function tenant() {
    return $("tenantId").value.trim();
  }

  function tenantField() {
    if (authMode() === "jwt") return {};
    const tid = tenant();
    if (!tid) throw new Error("Set tenant ID (AUTH_MODE=disabled)");
    return { tenant_id: tid };
  }

  function setOut(obj) {
    $("out").textContent =
      typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
  }

  function logErr(e) {
    setOut({ error: String(e.message || e), detail: e });
  }

  $("docsLink").href = `${apiBase()}/docs`;

  $("btnCreateIntake").onclick = async () => {
    try {
      const fd = new FormData();
      if (authMode() === "disabled") fd.append("tenant_id", tenant());
      const r = await fetch(`${apiBase()}/intakes`, {
        method: "POST",
        headers: headers(),
        body: fd,
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      $("intakeId").value = j.intake_id;
      $("intakeStatus").textContent = `Created (${j.tenant_id})`;
      $("btnUpload").disabled = false;
      $("btnMatchIntake").disabled = false;
      $("btnGapsIntake").disabled = false;
      $("btnExport").disabled = false;
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnUpload").onclick = async () => {
    const id = $("intakeId").value.trim();
    const f = $("fileInput").files[0];
    if (!id || !f) return;
    try {
      const fd = new FormData();
      if (authMode() === "disabled") fd.append("tenant_id", tenant());
      fd.append("file", f);
      const r = await fetch(`${apiBase()}/intakes/${encodeURIComponent(id)}/documents`, {
        method: "POST",
        headers: headers(),
        body: fd,
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnMatch").onclick = async () => {
    try {
      const body = {
        intended_use: $("intendedUse").value,
        device_description: $("deviceDesc").value,
        top_k: 10,
        include_query_features: true,
      };
      const r = await fetch(`${apiBase()}/device-match`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnMatchIntake").onclick = async () => {
    const id = $("intakeId").value.trim();
    if (!id) return;
    try {
      const body = {
        ...tenantField(),
        intake_id: id,
        top_k: 10,
        include_query_features: true,
        persist_query_features: false,
      };
      const r = await fetch(`${apiBase()}/device-match/from-intake`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnGaps").onclick = async () => {
    try {
      const body = {
        intended_use: $("intendedUse").value,
        device_description: $("deviceDesc").value,
        match_top_k: 5,
      };
      const r = await fetch(`${apiBase()}/device/evidence-gaps`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnGapsIntake").onclick = async () => {
    const id = $("intakeId").value.trim();
    if (!id) return;
    try {
      const body = {
        intended_use: "",
        device_description: "",
        intake_id: id,
        ...tenantField(),
        match_top_k: 5,
      };
      const r = await fetch(`${apiBase()}/device/evidence-gaps`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnExport").onclick = async () => {
    const id = $("intakeId").value.trim();
    if (!id) return;
    try {
      const q = new URLSearchParams(tenantField());
      const url = `${apiBase()}/intakes/${encodeURIComponent(id)}/export?${q}`;
      const r = await fetch(url, { method: "GET", headers: headers() });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        throw new Error(j.detail || r.statusText);
      }
      const blob = await r.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `regbuddy-intake-${id}.zip`;
      a.click();
      URL.revokeObjectURL(a.href);
      setOut({ ok: true, exported_bytes: blob.size });
    } catch (e) {
      logErr(e);
    }
  };

  $("btnCreateProject").onclick = async () => {
    try {
      const body = { name: $("projectName").value, ...tenantField() };
      const r = await fetch(`${apiBase()}/v2/projects`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      $("projectId").value = j.id;
      $("btnV2Intake").disabled = false;
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnV2Intake").onclick = async () => {
    const pid = $("projectId").value.trim();
    if (!pid) return;
    try {
      const body = {
        ...tenantField(),
        paste_text: [$("intendedUse").value, $("deviceDesc").value].filter(Boolean).join("\n"),
        fields: {
          intended_use: $("intendedUse").value,
          device_description: $("deviceDesc").value,
        },
      };
      const r = await fetch(`${apiBase()}/v2/projects/${encodeURIComponent(pid)}/intake`, {
        method: "POST",
        headers: { ...headers(), "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      $("btnV2Run").disabled = false;
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnV2Run").onclick = async () => {
    const pid = $("projectId").value.trim();
    if (!pid) return;
    try {
      const q = new URLSearchParams(tenantField());
      const r = await fetch(`${apiBase()}/v2/projects/${encodeURIComponent(pid)}/run?${q}`, {
        method: "POST",
        headers: headers(),
      });
      const j = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(j.detail || r.statusText);
      $("btnV2Review").disabled = false;
      setOut(j);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnV2Review").onclick = async () => {
    const pid = $("projectId").value.trim();
    if (!pid) return;
    try {
      const sections = ["executive_summary", "predicate_strategy", "evidence_gaps"];
      const results = [];
      for (const section_key of sections) {
        const r = await fetch(`${apiBase()}/v2/projects/${encodeURIComponent(pid)}/review`, {
          method: "POST",
          headers: { ...headers(), "Content-Type": "application/json" },
          body: JSON.stringify({ section_key, action: "accept", ...tenantField() }),
        });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(j.detail || r.statusText);
        results.push(j);
      }
      $("btnV2Export").disabled = false;
      setOut(results);
    } catch (e) {
      logErr(e);
    }
  };

  $("btnV2Export").onclick = async () => {
    const pid = $("projectId").value.trim();
    if (!pid) return;
    try {
      const q = new URLSearchParams(tenantField());
      const url = `${apiBase()}/v2/projects/${encodeURIComponent(pid)}/export?${q}`;
      const r = await fetch(url, { method: "GET", headers: headers() });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        throw new Error(j.detail || r.statusText);
      }
      const blob = await r.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `regbuddy-v2-packet-${pid.slice(0, 8)}.zip`;
      a.click();
      URL.revokeObjectURL(a.href);
      setOut({ ok: true, exported_bytes: blob.size });
    } catch (e) {
      logErr(e);
    }
  };
})();
