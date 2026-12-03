// VFQ HR desk navigation (loaded on every desk page via app_include_js).
//
// Users without System Manager never stay on the apps desktop: they are taken straight into
// the first VFQ HR workspace their roles allow (e.g. Self Service Portal or HR). The list of
// allowed workspaces comes from the server (boot `app_data` dock, already permission-filtered),
// so no role is hard-coded here. System Managers keep the normal desktop.
(function () {
	function restricted() {
		return !!(frappe.boot && frappe.boot.vfq_hr_only);
	}

	function on_desktop() {
		var path = (window.location.pathname || "").replace(/\/+$/, "");
		if (path !== "/desk" && path !== "/app") return false;
		var route = (frappe.get_route && frappe.get_route()) || [];
		return !route.length || !route[0] || route[0] === "desktop";
	}

	// The dock as this user sees it: the site's arrangement (boot.dock) when there is one,
	// else the app's own dock from app_data. Both are already permission-filtered.
	function vfq_dock() {
		var site = (frappe.boot.dock || {}).vfq_hr;
		if (site && site.length) return site;
		var app = (frappe.boot.app_data || []).find(function (a) {
			return a.app_name === "vfq_hr";
		});
		return (app && app.dock) || [];
	}

	function allowed_workspaces() {
		return vfq_dock()
			.filter(function (e) {
				return e.link_type === "Workspace";
			})
			.map(function (e) {
				return e.link_to;
			});
	}

	// The app's own workspaces (from boot) that this user may NOT open, e.g. "HR" for an employee.
	function on_blocked_vfq_workspace() {
		var route = (frappe.get_route && frappe.get_route()) || [];
		if (route[0] !== "Workspaces" || !route[1]) return false;
		var all = frappe.boot.vfq_hr_workspaces || [];
		return all.indexOf(route[1]) !== -1 && allowed_workspaces().indexOf(route[1]) === -1;
	}

	function landing_route() {
		try {
			var dock = vfq_dock();
			for (var i = 0; i < dock.length; i++) {
				var e = dock[i];
				if (e.link_type !== "Workspace" || !(frappe.ui.sidebar_item && frappe.ui.sidebar_item.get_route)) continue;
				var r = frappe.ui.sidebar_item.get_route(
					{ type: "Link", link_type: "Workspace", link_to: e.link_to, url: e.url },
					false
				);
				if (r) return r;
			}
		} catch (err) {
			// fall through to the default route
		}
		return frappe.boot.vfq_hr_route || "/app/hr";
	}

	var busy = false;
	function redirect_if_needed() {
		if (busy || !restricted() || !(on_desktop() || on_blocked_vfq_workspace())) return;
		busy = true;
		var target = landing_route();
		if (on_desktop()) {
			// A full load avoids a race on first page load where the URL changes but the apps
			// desktop stays on screen (and the VFQ HR tile then points at the current URL).
			window.location.replace(target);
			return;
		}
		frappe.set_route(target);
		setTimeout(function () {
			busy = false;
		}, 1000);
	}

	// An app tile whose link is the page already in the address bar does nothing in the
	// router; open it properly so the tile always works (all roles).
	$(document).on("click", "#page-desktop .desktop-icon a", function (e) {
		var href = $(this).attr("href") || "";
		if (!href || href.indexOf("/") !== 0) return;
		var here = window.location.pathname.replace(/\/+$/, "");
		if (href.replace(/\/+$/, "") === here) {
			e.preventDefault();
			e.stopImmediatePropagation();
			window.location.assign(href);
		}
	});

	if (frappe.boot && frappe.boot.vfq_hr_brand_color) {
		document.documentElement.style.setProperty("--vfq-brand", frappe.boot.vfq_hr_brand_color);
	}

	$(document).on("page-change", redirect_if_needed);
	if (frappe.router && frappe.router.on) frappe.router.on("change", redirect_if_needed);
	$(redirect_if_needed);
})();

// Workspace pages: a shortcut or card the user has no access to leaves an empty cell. Close those gaps,
// and hide headings that have nothing under them.
(function () {
	function tidy() {
		var editor = document.querySelector('[id^="page-Workspaces"] .codex-editor, .page-container[data-page-route="Workspaces"] .codex-editor');
		if (!editor || document.querySelector(".workspace-edit-mode, .editor-js-container.edit-mode")) return;
		var heading = null,
			filled = false;
		function close_heading() {
			if (heading) heading.classList.toggle("vfq-empty-block", !filled);
		}
		editor.querySelectorAll(".ce-block").forEach(function (block) {
			if (block.querySelector(".ce-header")) {
				close_heading();
				heading = block;
				filled = false;
			} else if (!block.querySelector(".spacer, .widget.spacer")) {
				var empty = !block.querySelector(".widget, .ce-paragraph, img, table") && !block.textContent.trim();
				block.classList.toggle("vfq-empty-block", empty);
				filled = filled || !empty;
			}
		});
		close_heading();
	}
	function run() {
		if (((frappe.get_route && frappe.get_route()) || [])[0] !== "Workspaces") return;
		[100, 400, 900, 1800, 3500].forEach(function (ms) {
			setTimeout(tidy, ms);
		});
	}
	$(document).on("page-change", run);
	if (frappe.router && frappe.router.on) frappe.router.on("change", run);
	$(run);
})();
