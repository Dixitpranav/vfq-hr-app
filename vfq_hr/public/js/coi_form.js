// Copyright (c) 2026, ERPion
// License: MIT
// /coi: Conflict of Interest declaration form (Save as Draft / Submit, signature pad, table rows).
(function () {
	const page = document.getElementById("coi-page");
	if (!page) return;
	const token = page.dataset.token;
	const sheet = page.querySelector(".coi-sheet.coi-editable");
	let dirty = false;

	const t = (s) => (window.__ ? window.__(s) : s);
	const call = (method, args) =>
		new Promise((resolve, reject) =>
			frappe.call({ method, args, callback: (r) => resolve(r.message || {}), error: reject })
		);
	const busy = (on) =>
		page.querySelectorAll(".coi-actions .coi-btn, [data-action='update']").forEach((b) => (b.disabled = on));

	// "Submit an updated declaration" (shown on a submitted, read-only declaration)
	page.querySelectorAll("[data-action='update']").forEach((btn) =>
		btn.addEventListener("click", () =>
			confirmBox(t("Start an updated declaration? Your current answers are copied so you only change what is new."), () =>
				call("vfq_hr.coi.start_updated_declaration", {}).then((m) => (window.location.href = m.url || "/coi"))
			)
		)
	);

	if (!sheet) return;

	// ---------------------------------------------------------------- follow-up questions
	function answer(field) {
		const el = sheet.querySelector(`input[name="${field}"]:checked`);
		return el ? el.value : "";
	}
	function refreshFollowUps() {
		sheet.querySelectorAll("[data-follow]").forEach((el) => {
			const on = answer(el.dataset.follow) === el.dataset.when;
			el.classList.toggle("coi-disabled", !on);
			el.querySelectorAll("input, select").forEach((i) => (i.disabled = !on));
		});
	}
	sheet.addEventListener("change", (e) => {
		dirty = true;
		if (e.target.type === "radio") refreshFollowUps();
	});
	sheet.addEventListener("input", () => (dirty = true));
	refreshFollowUps();

	// ---------------------------------------------------------------- table rows
	function blankRow(tbody) {
		const row = tbody.rows[tbody.rows.length - 1].cloneNode(true);
		row.querySelectorAll("input").forEach((i) => (i.value = ""));
		row.querySelectorAll("select").forEach((s) => (s.selectedIndex = 0));
		return row;
	}
	sheet.addEventListener("click", (e) => {
		const add = e.target.closest(".coi-add");
		if (add) {
			const tbody = sheet.querySelector(`table[data-table="${add.dataset.add}"] tbody`);
			tbody.appendChild(blankRow(tbody));
			dirty = true;
			return;
		}
		const del = e.target.closest(".coi-del");
		if (del) {
			const tr = del.closest("tr");
			const tbody = tr.parentElement;
			if (tbody.rows.length > 1) tr.remove();
			else tr.querySelectorAll("input, select").forEach((i) => (i.value = ""));
			dirty = true;
		}
	});

	// ---------------------------------------------------------------- signature pad
	const canvas = sheet.querySelector("canvas[data-signature]");
	let signed = false;
	let signature = canvas && canvas.dataset.existing ? canvas.dataset.existing : "";
	if (canvas) {
		const ctx = canvas.getContext("2d");
		const ratio = Math.max(window.devicePixelRatio || 1, 1);
		const size = () => {
			const w = canvas.clientWidth || 520;
			canvas.width = w * ratio;
			canvas.height = 130 * ratio;
			ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
			ctx.lineWidth = 2;
			ctx.lineCap = "round";
			ctx.lineJoin = "round";
			ctx.strokeStyle = "#111";
			if (signature) {
				const img = new Image();
				img.onload = () => ctx.drawImage(img, 0, 0, w, 130);
				img.src = signature;
			}
		};
		size();
		let drawing = false;
		const pos = (e) => {
			const r = canvas.getBoundingClientRect();
			return [e.clientX - r.left, e.clientY - r.top];
		};
		canvas.addEventListener("pointerdown", (e) => {
			drawing = true;
			canvas.setPointerCapture(e.pointerId);
			const [x, y] = pos(e);
			ctx.beginPath();
			ctx.moveTo(x, y);
		});
		canvas.addEventListener("pointermove", (e) => {
			if (!drawing) return;
			const [x, y] = pos(e);
			ctx.lineTo(x, y);
			ctx.stroke();
			signed = true;
			dirty = true;
		});
		const end = () => {
			if (!drawing) return;
			drawing = false;
			if (signed) signature = canvas.toDataURL("image/png");
		};
		canvas.addEventListener("pointerup", end);
		canvas.addEventListener("pointerleave", end);
		sheet.querySelector(".coi-sig-clear").addEventListener("click", () => {
			ctx.clearRect(0, 0, canvas.width, canvas.height);
			signature = "";
			signed = false;
			dirty = true;
		});
	}

	// ---------------------------------------------------------------- collect + save
	function collect() {
		const data = {};
		sheet.querySelectorAll(".coi-yn-group[data-yn]").forEach((g) => (data[g.dataset.yn] = answer(g.dataset.yn)));
		sheet.querySelectorAll("[data-field]").forEach((el) => {
			data[el.dataset.field] = el.type === "checkbox" ? (el.checked ? 1 : 0) : el.value;
		});
		sheet.querySelectorAll("table[data-table]").forEach((table) => {
			data[table.dataset.table] = Array.from(table.tBodies[0].rows)
				.map((tr) => {
					const row = {};
					tr.querySelectorAll("[data-col]").forEach((i) => (row[i.dataset.col] = i.value.trim()));
					return row;
				})
				.filter((row) => Object.values(row).some((v) => v));
		});
		data.signature = signature;
		return data;
	}

	function save(submit) {
		busy(true);
		return call("vfq_hr.coi.save_declaration", { token, data: JSON.stringify(collect()), submit: submit ? 1 : 0 })
			.then((m) => {
				dirty = false;
				if (submit) {
					window.location.href = "/coi";
					return;
				}
				const saved = page.querySelector("[data-saved]");
				if (saved) saved.textContent = t("Draft saved") + " " + new Date().toLocaleTimeString();
				if (frappe.show_alert) frappe.show_alert({ message: m.message, indicator: "green" }, 5);
			})
			.finally(() => busy(false));
	}

	function confirmBox(message, yes) {
		if (frappe.confirm) frappe.confirm(message, yes);
		else if (window.confirm(message)) yes();
	}

	page.querySelector("[data-action='draft']").addEventListener("click", () => save(false));
	page.querySelector("[data-action='submit']").addEventListener("click", () =>
		confirmBox(
			t("Submit your Conflict of Interest declaration? After submitting you cannot change it; HR can send it back if a correction is needed."),
			() => save(true)
		)
	);
	window.addEventListener("beforeunload", (e) => {
		if (dirty) {
			e.preventDefault();
			e.returnValue = "";
		}
	});
})();
