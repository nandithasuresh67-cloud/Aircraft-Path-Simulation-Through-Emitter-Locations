import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import tkintermapview
import math
import base64
import tempfile
import os
from PIL import Image, ImageDraw, ImageTk
try:
    import openpyxl
    EXCEL_OK = True
except ImportError:
    EXCEL_OK = False


# ── Real aircraft shape — top-down view with wings and tail ──
def make_aircraft_icon(size=48):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d   = ImageDraw.Draw(img)
    cx, cy = size // 2, size // 2
    s = size / 48.0   # scale factor relative to original design size

    # --- Single clean top-down jet silhouette (nose up / north) ---
    body = [
        (cx,                cy - 22*s),   # nose tip
        (cx - 2*s,          cy - 14*s),   # nose taper
        (cx - 4*s,          cy - 6*s),    # fuselage shoulder L
        (cx - 22*s,         cy + 2*s),    # left wingtip (leading)
        (cx - 20*s,         cy + 6*s),    # left wingtip (trailing)
        (cx - 5*s,          cy + 4*s),    # wing root L (trailing)
        (cx - 4*s,          cy + 12*s),   # fuselage taper into tail L
        (cx - 12*s,         cy + 20*s),   # tail fin L tip
        (cx - 3*s,          cy + 16*s),   # tail root L
        (cx,                cy + 18*s),   # tail centre
        (cx + 3*s,          cy + 16*s),   # tail root R
        (cx + 12*s,         cy + 20*s),   # tail fin R tip
        (cx + 4*s,          cy + 12*s),   # fuselage taper into tail R
        (cx + 5*s,          cy + 4*s),    # wing root R (trailing)
        (cx + 20*s,         cy + 6*s),    # right wingtip (trailing)
        (cx + 22*s,         cy + 2*s),    # right wingtip (leading)
        (cx + 4*s,          cy - 6*s),    # fuselage shoulder R
        (cx + 2*s,          cy - 14*s),   # nose taper
    ]
    d.polygon(body, fill=(25, 28, 32, 255), outline=(230, 235, 240, 220))

    # --- Cockpit window ---
    d.ellipse((cx - 2*s, cy - 18*s, cx + 2*s, cy - 11*s),
              fill=(170, 215, 255, 255))

    return img   # return PIL image, NOT PhotoImage yet

# ── CHANGE 2: Build a small yellow dot for waypoints ──
def make_waypoint_dot(size=14):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d   = ImageDraw.Draw(img)
    d.ellipse((1, 1, size-2, size-2),
              fill=(30, 100, 255, 230), outline=(255, 255, 255, 200), width=1)
    return ImageTk.PhotoImage(img)


# ── REQ 8: Small red dot for enemy — no location pin ──
def make_enemy_dot(size=12):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d   = ImageDraw.Draw(img)
    d.ellipse((1, 1, size-2, size-2),
              fill=(220, 40, 40, 240), outline=(255, 150, 150, 200), width=1)
    return ImageTk.PhotoImage(img)


# ── START marker — bright green circle ──
def make_start_icon(size=28):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d   = ImageDraw.Draw(img)
    # Outer glow ring
    d.ellipse((0, 0, size-1, size-1),
              fill=(0, 220, 80, 60), outline=(0, 255, 100, 200), width=2)
    # Inner filled circle
    d.ellipse((4, 4, size-5, size-5),
              fill=(0, 200, 70, 240), outline=(255, 255, 255, 230), width=2)
    return ImageTk.PhotoImage(img)


# ── DEST marker — bright orange circle ──
def make_dest_icon(size=28):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d   = ImageDraw.Draw(img)
    # Outer glow ring
    d.ellipse((0, 0, size-1, size-1),
              fill=(255, 140, 0, 60), outline=(255, 165, 0, 200), width=2)
    # Inner filled circle
    d.ellipse((4, 4, size-5, size-5),
              fill=(230, 110, 0, 240), outline=(255, 255, 255, 230), width=2)
    return ImageTk.PhotoImage(img)


# ── Rotate aircraft icon to face the direction of travel ──
def get_rotated_icon(heading_deg):
    """
    heading_deg: 0 = North (up), 90 = East (right), 180 = South, 270 = West
    PIL rotate is anti-clockwise, so we negate it.
    Aircraft image is drawn pointing UP (north) by default.
    """
    rotated = _aircraft_img_pil.rotate(-heading_deg, expand=False)
    return ImageTk.PhotoImage(rotated)


def calc_heading(lat1, lon1, lat2, lon2):
    """Return compass heading in degrees from point1 to point2."""
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    angle = math.degrees(math.atan2(dlon, dlat))
    return angle % 360




# ── Embedded application icon (base64 .ico) — no external file or internet needed ──
APP_ICON_B64 = (
    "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"
)


waypoints = []
enemy_circles = []
enemy_markers = []
enemy_data_store = []
wp_markers    = []
aircraft_path = None
flight_path   = None
aircraft_marker = None
alert_marker  = None   # red alert marker on map during threat

# ── REQ 4 & 6: mouse mode — "none", "enemy", "waypoint" ──
mouse_mode = "none"

# ── REQ 7: pause and speed control globals ──
is_paused       = False
animation_after = None
aircraft_step   = 0
# ── Live aircraft position updated every animation step ──
live_ac_lat     = None
live_ac_lon     = None
live_ac_heading = 0
distance_traveled_km = 0


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance in km between two lat/lon points."""
    R = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2-lat1)
    dl = math.radians(lon2-lon1)
    a  = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(a))

# ── CHANGE 1 & 2: icon references (created after root is ready) ──
aircraft_icon  = None
waypoint_dot   = None
enemy_dot      = None
start_icon     = None   # green START marker
dest_icon      = None   # orange DEST marker
_aircraft_img_pil = None

current_checkpoint = 0
enemy_color_cache = {}

colors = [
    "#ff0000",
    "#00ff00",
    "#00ffff",
    "#ffff00",
    "#ff00ff",
    "#00aaff",
    "#ff8800",
    "#ffffff"
]

def get_enemy_color(name):

    if name not in enemy_color_cache:
        enemy_color_cache[name] = colors[len(enemy_color_cache) % len(colors)]

    return enemy_color_cache[name]

def bearing_between(lat1, lon1, lat2, lon2):

    y = math.sin(math.radians(lon2-lon1)) * math.cos(math.radians(lat2))

    x = (
        math.cos(math.radians(lat1))*math.sin(math.radians(lat2))
        -
        math.sin(math.radians(lat1))*math.cos(math.radians(lat2))
        * math.cos(math.radians(lon2-lon1))
    )

    return (math.degrees(math.atan2(y,x))+360)%360

def get_direction(b):

    dirs = [
        "N",
        "NE",
        "E",
        "SE",
        "S",
        "SW",
        "W",
        "NW"
    ]

    return dirs[int((b+22.5)//45)%8]
def update_display_unit(ac_lat, ac_lon):

    detected = []

    for enemy in enemy_data_store:

        name = enemy[0]
        elat = enemy[1]
        elon = enemy[2]
        rng = enemy[3]
        sym = enemy[4] if len(enemy) > 4 else "?"

        dist = haversine_km(ac_lat, ac_lon, elat, elon)

        if dist <= rng:

            bearing = bearing_between(ac_lat, ac_lon, elat, elon)

            detected.append(

                (
                    name,
                    sym,
                    elat,
                    elon,
                    dist,
                    bearing,
                    get_direction(bearing),
                    rng,
                    "LOCKED"
                )

            )

    detected.sort(key=lambda x: x[4])

    if detected:
        nearest = detected[0]

        du_dist_val.config(text=f"{nearest[4]:.1f} km")
        du_bear_val.config(text=f"{nearest[5]:.1f}°")
        du_dir_val.config(text=nearest[6])

        if nearest[4] <= nearest[7]:
            du_stat_val.config(text="DETECTED", fg="red")
        else:
            du_stat_val.config(text="SAFE", fg="green")
    else:
        du_dist_val.config(text="--")
        du_bear_val.config(text="--")
        du_dir_val.config(text="--")
        du_stat_val.config(text="SAFE", fg="green")

    return detected
def refresh_enemy_highlights(names):
    return

# =========================
# MAIN WINDOW
# =========================
def redraw_wp_markers():
    """Delete all existing WP markers and redraw with correct labels."""
    global wp_markers
    # Delete old markers
    for m in wp_markers:
        try: m.delete()
        except: pass
    wp_markers = []

    total = len(waypoints)
    for i, (lat, lon) in enumerate(waypoints):
        if i == 0:
            # First point = START
            m = map_widget.set_marker(
                lat, lon,
                text="START",
                icon=start_icon,
                icon_anchor="center"
            )
        elif i == total - 1:
            # Last point = DEST
            m = map_widget.set_marker(
                lat, lon,
                text="DEST",
                icon=dest_icon,
                icon_anchor="center"
            )
        else:
            # Middle points = WP2, WP3...
            m = map_widget.set_marker(
                lat, lon,
                text=f"WP{i+1}",
                icon=waypoint_dot,
                icon_anchor="center"
            )
        wp_markers.append(m)


def add_checkpoint():
    global flight_path

    lat = float(aircraft_latitude.get())
    lon = float(aircraft_longitude.get())

    waypoints.append((lat, lon))

    # Redraw all markers with correct labels
    redraw_wp_markers()

    # Redraw path connecting all waypoints
    if flight_path:
        flight_path.delete()
    if len(waypoints) >= 2:
        flight_path = map_widget.set_path(
            waypoints,
            color="#1a1a1a",
            width=2
        )

    du_text.insert("end", f"WP{len(waypoints)} : {lat}, {lon}\n")
    update_wp_list()
    _autosave()


# -------------------------------
# NEW FUNCTION (NOT INSIDE add_checkpoint)
# -------------------------------

def start_simulation():

    global aircraft_marker, is_paused, animation_after

    if len(waypoints) < 2:
        du_text.insert("end", "Add at least 2 checkpoints.\n")
        return

    # Reset pause state
    is_paused = False
    if animation_after:
        root.after_cancel(animation_after)

    du_text.insert("end", "\nFlight Started\n")
    # FIX: show PAUSE when simulation is running
    btn_pause.config(text="🟠 PAUSE", bg="#D97706", fg="white")
    btn_start.config(text="⟳ Restart")

    if aircraft_marker:
        aircraft_marker.delete()

    lat, lon = waypoints[0]
    aircraft_marker = map_widget.set_marker(
        lat, lon, text="", icon=aircraft_icon, icon_anchor="center"
    )
    move_aircraft(0)


def move_aircraft(index):
    global aircraft_marker, animation_after, aircraft_step
    aircraft_step = index

    if index >= len(waypoints) - 1:
        du_text.insert("end", "\nFlight Completed\n")
        return

    start_lat, start_lon = waypoints[index]
    end_lat,   end_lon   = waypoints[index + 1]
    steps = 120

    heading      = calc_heading(start_lat, start_lon, end_lat, end_lon)
    rotated_icon = get_rotated_icon(heading)

    # New leg, new heading — the marker's icon must be refreshed once
    # here (recreate is unavoidable for an icon change with
    # tkintermapview), then subsequent per-step frames within this leg
    # will only reposition it via set_position(), not recreate it.
    if aircraft_marker:
        aircraft_marker.delete()
    aircraft_marker = map_widget.set_marker(
        start_lat, start_lon, text="", icon=rotated_icon, icon_anchor="center"
    )

    def animate(step):
        global aircraft_marker, animation_after

        # ── REQ 7: check pause ──
        if is_paused:
            # Keep checking every 200ms until unpaused
            animation_after = root.after(200, lambda: animate(step))
            return

        if step > steps:
            du_text.insert("end", f"Reached WP{index+2}\n")
            move_aircraft(index + 1)
            return

        lat = start_lat + (end_lat - start_lat) * step / steps
        lon = start_lon + (end_lon - start_lon) * step / steps
        
        global distance_traveled_km

        distance_traveled_km = (
         haversine_km(start_lat, start_lon, lat, lon)
          + sum(
        haversine_km(*waypoints[i], *waypoints[i+1])
        for i in range(index)
    )
     )
        # ── Update live position for radar ──
        global live_ac_lat
        global live_ac_lon
        global live_ac_heading

        live_ac_lat = lat
        live_ac_lon = lon
        live_ac_heading = heading

        # ── Check threats every step ──
        check_threats(lat, lon)
        detected = update_display_unit(lat, lon)

        # NOTE: draw_radar() is intentionally NOT called here. The radar
        # is a full-HUD redraw (rings, sweep, blips, alert panel) and is
        # already refreshed independently every 80ms by animate_radar()
        # using live_ac_lat/live_ac_lon, which is updated above on every
        # step. Calling the same full redraw again here as well made the
        # aircraft's own movement stutter, since a full radar rebuild
        # could take longer than the per-step delay (as low as 20ms at
        # max speed). Removing the duplicate call keeps the radar
        # updating at a smooth, consistent 80ms cadence while freeing
        # the aircraft marker to move every step without contention.

        # Reposition the existing marker instead of delete+recreate.
        # tkintermapview markers support set_position(), which moves the
        # marker in place — deleting and recreating it every step made
        # the marker vanish for one instant each frame, which read as a
        # blink/flicker, especially at low delay (high speed). The icon
        # only changes once per leg (when heading changes at move_aircraft
        # start), so we create the marker once per leg and just move it.
        if aircraft_marker is None:
            aircraft_marker = map_widget.set_marker(
                lat, lon, text="", icon=rotated_icon, icon_anchor="center"
            )
        else:
            try:
                aircraft_marker.set_position(lat, lon)
            except Exception:
                # Fallback for tkintermapview versions without
                # set_position — keep old delete+recreate behavior.
                aircraft_marker.delete()
                aircraft_marker = map_widget.set_marker(
                    lat, lon, text="", icon=rotated_icon, icon_anchor="center"
                )

        # ── REQ 7: speed_var is 1-10 (user-facing), convert to delay ──
        # Speed 1 = slowest (300ms), Speed 10 = fastest (20ms)
        delay = max(20, 320 - int(speed_var.get()) * 30)
        animation_after = root.after(delay, lambda: animate(step + 1))

    animate(0)


def toggle_pause():
    global is_paused
    is_paused = not is_paused
    if is_paused:
        btn_pause.config(text="🟢 RESUME", bg="#15803D", fg="white")
        du_text.insert("end", "⏸ Paused\n")
    else:
        btn_pause.config(text="🟠 PAUSE", bg="#D97706", fg="white")
        du_text.insert("end", "▶ Resumed\n")


def check_threats(lat, lon):
    """Check aircraft vs all enemies. Update radar, status bar, DU log, map alert."""
    global alert_marker

    threats     = []
    for item in enemy_data_store:
        name = item[0]; elat = item[1]; elon = item[2]
        rng  = item[3]; sym  = item[4] if len(item) > 4 else "?"
        dist = haversine_km(lat, lon, elat, elon)
        if dist < rng:
            threats.append((name, sym, dist, rng))

    # ── Radar threat label ──
    if threats:
        t = "  ".join(f"[{e[1]}]{e[0]}" for e in threats)
        threat_label.config(text=f"⚠ THREAT: {t}", fg="#ff2200")
    else:
        threat_label.config(text="● SYSTEM READY", fg="#00aa00")

    # ── DU log — the log panel is hidden in the current UI, so the
    # per-step insert()/see() calls here were pure wasted work on every
    # animation frame (Text widget mutation + forced scroll layout).
    # du_text still exists and other call sites still log normally;
    # this hot path specifically is skipped since nothing renders it. ──
    # for name, sym, dist, rng in threats:
    #     msg = f"⚠ [{sym}]{name} dist:{dist:.0f}km R:{rng:.0f}km\n"
    #     du_text.insert(tk.END, msg, "threat")
    # if threats:
    #     du_text.tag_config("threat", foreground="#ff4400")
    #     du_text.see(tk.END)

    # ── Alert marker on map ──
    try:
        if alert_marker:
            alert_marker.delete()
    except: pass
    alert_marker = None

    if threats:
        names = " + ".join(f"[{e[1]}]" for e in threats)
def add_enemy():

    enemy = enemy_id.get()
    sym   = enemy_symbol.get()   # ── REQ 2: get selected symbol ──

    lat = float(latitude.get())
    lon = float(longitude.get())
    rng = float(enemy_range.get())

    # ── REQ 8: red dot only, no location pin ──
    marker = map_widget.set_marker(
        lat, lon,
        text=f"{enemy}[{sym}]",
        icon=enemy_dot,
        icon_anchor="center"
    )

    draw_enemy_range(lat, lon, rng, name=enemy, sym=sym)

    enemy_markers.append(marker)

    # ── ADD: store for listbox display (with symbol) ──
    enemy_data_store.append((enemy, lat, lon, rng, sym))

    map_widget.set_position(
        lat,
        lon
    )

    map_widget.set_zoom(8)

    # Show information in DU
    du_text.insert(
        tk.END,
        f"Enemy : {enemy}\n"
    )

    du_text.insert(
        tk.END,
        f"Latitude : {lat}\n"
    )

    du_text.insert(
        tk.END,
        f"Longitude : {lon}\n"
    )

    du_text.insert(
        tk.END,
        f"Range : {rng}\n\n"
    )

    # ── ADD 2: refresh enemy zones listbox ──
    update_enemy_list()
    _autosave()

def draw_enemy_range(lat, lon, radius_km, name="", sym=""):
    # Denser point sampling (every 1° instead of 5°) gives a visibly
    # smoother, rounder circle on the map — same projection math, just
    # higher resolution, no geometry/logic change.
    points = []
    for angle in range(0, 361, 1):
        dx = radius_km / 111
        dy = radius_km / (111 * math.cos(math.radians(lat)))
        x  = lat + dx * math.cos(math.radians(angle))
        y  = lon + dy * math.sin(math.radians(angle))
        points.append((x, y))
    points.append(points[0])

    # Faint wider glow pass beneath the main line fakes anti-aliasing on
    # Tkinter's Canvas (which has no native AA for paths).
    glow = map_widget.set_path(points, color="#ff6666", width=6)
    enemy_circles.append(glow)

    circle = map_widget.set_path(points, color="red", width=2)
    enemy_circles.append(circle)



# ── SAVE MISSION — opens a Save As dialog so user picks location/filename ──
def _write_mission_file(path):
    """Internal: writes current mission state to the given path (no dialog)."""
    with open(path, "w") as f:
        f.write("# AIRCRAFT\n")
        f.write(f"AIRCRAFT,{aircraft_type.get()},{speed_var.get()}\n")
        f.write("# ENEMIES\n")
        for item in enemy_data_store:
            sym = item[4] if len(item) > 4 else "0"
            f.write(f"ENEMY,{item[0]},{item[1]},{item[2]},{item[3]},{sym}\n")
        f.write("# WAYPOINTS\n")
        for lat, lon in waypoints:
            f.write(f"WAYPOINT,{lat},{lon}\n")


def _autosave():
    """Silent autosave used internally on add/edit actions — no dialog."""
    try:
        du_text.get("1.0", "1.1")
    except Exception:
        return
    try:
        _write_mission_file("flight_data.txt")
    except Exception:
        pass


def save_data():
    # Guard: only save after app is fully loaded
    try:
        du_text.get("1.0", "1.1")
    except Exception:
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Save Mission As"
    )
    if not path:
        du_text.insert(tk.END, "✘ Save cancelled.\n")
        return

    _write_mission_file(path)
    du_text.insert(tk.END, f"✔ Mission saved to {path}\n")


# ── LOAD MISSION — opens a file selection dialog, clears current mission first ──
def load_data():
    global flight_path

    path = filedialog.askopenfilename(
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Load Mission File"
    )
    if not path:
        du_text.insert(tk.END, "✘ Load cancelled.\n")
        return

    try:
        with open(path, "r") as f:
            lines = f.readlines()
    except FileNotFoundError:
        du_text.insert(tk.END, f"✘ {path} not found.\n")
        return

    # Clear currently loaded mission before loading the new one
    reset_all()

    existing_enemies = {(e[0], round(e[1], 6), round(e[2], 6)) for e in enemy_data_store}
    existing_waypoints = {(round(w[0], 6), round(w[1], 6)) for w in waypoints}

    for line in lines:
        line = line.strip()
        if line.startswith("#") or line == "":
            continue

        parts = line.split(",")

        if parts[0] == "AIRCRAFT" and len(parts) >= 3:
            try:
                aircraft_type.set(parts[1])
                speed_var.set(int(parts[2]))
            except Exception:
                pass
            continue

        if parts[0] == "ENEMY" and len(parts) >= 5:
            name = parts[1]
            lat  = float(parts[2])
            lon  = float(parts[3])
            rng  = float(parts[4])
            sym  = parts[5] if len(parts) > 5 else "0"

            key = (name, round(lat, 6), round(lon, 6))
            if key in existing_enemies:
                continue   # already on the map — don't add again

            marker = map_widget.set_marker(
                lat, lon,
                text=f"{name}[{sym}]",
                icon=enemy_dot,
                icon_anchor="center"
            )
            draw_enemy_range(lat, lon, rng, name=name, sym=sym)
            enemy_markers.append(marker)
            enemy_data_store.append((name, lat, lon, rng, sym))
            existing_enemies.add(key)
            du_text.insert(tk.END, f"Loaded Enemy: {name}[{sym}]\n")

        elif parts[0] == "WAYPOINT" and len(parts) == 3:
            lat = float(parts[1])
            lon = float(parts[2])

            key = (round(lat, 6), round(lon, 6))
            if key in existing_waypoints:
                continue   # already on the map — don't add again

            waypoints.append((lat, lon))
            existing_waypoints.add(key)
            du_text.insert(tk.END, f"Loaded WP{len(waypoints)}: {lat}, {lon}\n")

    # Redraw all markers + path after loading
    redraw_wp_markers()
    if len(waypoints) >= 2:
        if flight_path:
            flight_path.delete()
        flight_path = map_widget.set_path(waypoints, color="#1a1a1a", width=2)

    update_wp_list()
    update_enemy_list()
    try:
        draw_radar()
    except Exception:
        pass
    du_text.insert(tk.END, f"✔ Mission loaded from {path}\n")


def save_excel():
    """Save Mission — writes enemies + waypoints to a plain .txt file."""
    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Save Mission As"
    )
    if not path:
        return

    try:
        with open(path, "w") as f:
            f.write("# ENEMIES\n")
            for item in enemy_data_store:
                sym = item[4] if len(item) > 4 else "0"
                f.write(f"ENEMY,{item[0]},{item[1]},{item[2]},{item[3]},{sym}\n")
            f.write("# WAYPOINTS\n")
            for lat, lon in waypoints:
                f.write(f"WAYPOINT,{lat},{lon}\n")
        du_text.insert(tk.END, f"✔ Saved Mission to: {path.split('/')[-1]}\n")
    except Exception as e:
        messagebox.showerror("Save Error", str(e))


def load_excel():
    """Load Mission — reads enemies + waypoints from a plain .txt file."""
    global flight_path

    path = filedialog.askopenfilename(
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Load Mission File"
    )
    if not path:
        return

    try:
        with open(path, "r") as f:
            lines = f.readlines()
    except Exception as e:
        messagebox.showerror("Error", f"Could not open:\n{e}")
        return

    existing_enemies = {(e[0], round(e[1], 6), round(e[2], 6)) for e in enemy_data_store}
    existing_waypoints = {(round(w[0], 6), round(w[1], 6)) for w in waypoints}

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        parts = line.split(",")

        if parts[0] == "ENEMY" and len(parts) >= 5:
            try:
                name = parts[1]
                lat  = float(parts[2])
                lon  = float(parts[3])
                rng  = float(parts[4])
                sym  = parts[5] if len(parts) > 5 else "0"

                key = (name, round(lat, 6), round(lon, 6))
                if key in existing_enemies:
                    continue

                marker = map_widget.set_marker(
                    lat, lon, text=f"{name}[{sym}]",
                    icon=enemy_dot, icon_anchor="center")
                draw_enemy_range(lat, lon, rng, name=name, sym=sym)
                enemy_markers.append(marker)
                enemy_data_store.append((name, lat, lon, rng, sym))
                existing_enemies.add(key)
                du_text.insert(tk.END, f"Loaded Enemy: {name}[{sym}]\n")
            except Exception:
                pass

        elif parts[0] == "WAYPOINT" and len(parts) == 3:
            try:
                lat = float(parts[1])
                lon = float(parts[2])

                key = (round(lat, 6), round(lon, 6))
                if key in existing_waypoints:
                    continue

                waypoints.append((lat, lon))
                existing_waypoints.add(key)
                du_text.insert(tk.END, f"Loaded WP{len(waypoints)}: {lat}, {lon}\n")
            except Exception:
                pass

    redraw_wp_markers()
    if len(waypoints) >= 2:
        if flight_path:
            flight_path.delete()
        flight_path = map_widget.set_path(waypoints, color="#1a1a1a", width=2)

    update_wp_list()
    update_enemy_list()
    du_text.insert(tk.END, "✔ Mission Load complete.\n")


# ── REQ 5: Load ONLY enemy zones from a text file ──
def load_enemy_excel():
    """Load Enemy — reads ONLY enemy zone data from a plain .txt file."""
    path = filedialog.askopenfilename(
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Load Enemies from Text File"
    )
    if not path: return

    try:
        with open(path, "r") as f:
            lines = f.readlines()
    except Exception as e:
        messagebox.showerror("Error", f"Could not open:\n{e}")
        return

    existing_enemies = {(e[0], round(e[1], 6), round(e[2], 6)) for e in enemy_data_store}
    loaded_count = 0

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(",")
        if parts[0] != "ENEMY" or len(parts) < 5:
            continue
        try:
            name = parts[1]
            lat  = float(parts[2])
            lon  = float(parts[3])
            rng  = float(parts[4])
            sym  = parts[5] if len(parts) > 5 else "0"

            key = (name, round(lat, 6), round(lon, 6))
            if key in existing_enemies:
                continue   # already on the map — don't add again

            marker = map_widget.set_marker(
                lat, lon, text=f"{name}[{sym}]",
                icon=enemy_dot, icon_anchor="center")
            draw_enemy_range(lat, lon, rng, name=name, sym=sym)
            enemy_markers.append(marker)
            enemy_data_store.append((name, lat, lon, rng, sym))
            existing_enemies.add(key)
            du_text.insert(tk.END, f"Loaded Enemy: {name}[{sym}]\n")
            loaded_count += 1
        except Exception:
            pass

    update_enemy_list()
    _autosave()

    if loaded_count == 0:
        du_text.insert(tk.END, "No new enemies loaded (already on map or empty file).\n")
    else:
        du_text.insert(tk.END, f"✔ Loaded {loaded_count} enemy zone(s) from text file.\n")


def reset_all():
    """Clear all enemies, waypoints, aircraft from map and memory."""
    global flight_path, aircraft_marker, is_paused, animation_after

    # Cancel animation
    is_paused = False
    if animation_after:
        root.after_cancel(animation_after)
        animation_after = None

    # ── Nuclear clear — removes ALL markers and paths from map ──
    try: map_widget.delete_all_marker()
    except: pass
    try: map_widget.delete_all_path()
    except: pass

    # Clear aircraft marker reference
    aircraft_marker = None
    flight_path     = None
    live_ac_lat     = None
    live_ac_lon     = None
    alert_marker    = None

    # Reset threat displays
    try: threat_label.config(text="● SYSTEM READY", fg="#00aa00")
    except: pass
    try: status_threat.config(text="● READY", fg="#00cc00")
    except: pass

    # Clear all memory lists
    waypoints.clear()
    enemy_markers.clear()
    enemy_circles.clear()
    enemy_data_store.clear()
    wp_markers.clear()

    # Clear listboxes and log
    update_wp_list()
    update_enemy_list()
    du_text.insert(tk.END, "🔄 Reset complete.\n")
    btn_pause.config(text="🟠 PAUSE", bg="#D97706", fg="white")
    btn_start.config(text="▶ Start")


def on_aircraft_change(event):
    """Set speed level (1-10) based on selected aircraft type."""
    ac = aircraft_type.get()
    # Higher number = faster (1=slowest, 10=fastest)
    speeds = {
        "F-22 Raptor": 10,   # fastest
        "Rafale":       8,
        "Su-30 MKI":    7,
        "MiG-29":       5,
        "Tejas Mk2":    3,   # slowest
    }
    speed_var.set(speeds.get(ac, 5))
    du_text.insert(tk.END, f"✈ Aircraft: {ac}  Speed: {speeds.get(ac,5)}/10\n")


# ── REQ 4 & 6: Mouse click handler — does enemy OR waypoint based on mode ──
def on_map_click(coords):
    global mouse_mode, flight_path
    lat, lon = coords

    if mouse_mode == "enemy":
        # Place enemy at clicked location using current form values
        enemy  = enemy_id.get()
        sym    = enemy_symbol.get()
        rng    = float(enemy_range.get())

        marker = map_widget.set_marker(
            lat, lon,
            text=f"{enemy}[{sym}]",
            icon=enemy_dot,
            icon_anchor="center"
        )
        draw_enemy_range(lat, lon, rng, name=enemy, sym=sym)
        enemy_markers.append(marker)
        enemy_data_store.append((enemy, lat, lon, rng, sym))

        # Fill spinboxes with clicked coords
        latitude.delete(0, tk.END);  latitude.insert(0, f"{lat:.4f}")
        longitude.delete(0, tk.END); longitude.insert(0, f"{lon:.4f}")

        du_text.insert(tk.END, f"[MOUSE] Enemy {enemy}[{sym}] @ ({lat:.4f}, {lon:.4f})\n")
        update_enemy_list()
        _autosave()

    elif mouse_mode == "waypoint":
        waypoints.append((lat, lon))

        redraw_wp_markers()

        if flight_path:
            flight_path.delete()
        if len(waypoints) >= 2:
            flight_path = map_widget.set_path(
                waypoints,
                color="#1a1a1a",
                width=2
            )

        aircraft_latitude.delete(0, tk.END)
        aircraft_latitude.insert(0, f"{lat:.4f}")
        aircraft_longitude.delete(0, tk.END)
        aircraft_longitude.insert(0, f"{lon:.4f}")

        du_text.insert(tk.END, f"[MOUSE] WP{len(waypoints)} @ ({lat:.4f}, {lon:.4f})\n")
        update_wp_list()
        _autosave()


def set_mouse_mode(mode):
    """Toggle mouse mode and update button colours to show active state."""
    global mouse_mode
    mouse_mode = mode
    if mode == "enemy":
        btn_mouse_enemy.config(bg="#1D4ED8", relief="sunken")
        btn_mouse_wp.config(bg=GRAY_BTN,     relief="flat")
        du_text.insert(tk.END, "🖱 Click map to place Enemy\n")
    elif mode == "waypoint":
        btn_mouse_wp.config(bg="#1D4ED8",   relief="sunken")
        btn_mouse_enemy.config(bg=GRAY_BTN, relief="flat")
        du_text.insert(tk.END, "🖱 Click map to add Waypoint\n")
    else:
        btn_mouse_enemy.config(bg=GRAY_BTN, relief="flat")
        btn_mouse_wp.config(bg=GRAY_BTN,    relief="flat")
        du_text.insert(tk.END, "🖱 Mouse mode OFF\n")


# ── REQ 6: Save ONLY waypoints (aircraft path) to a named Excel file ──
def save_waypoints_excel():
    """Save Waypoint — writes the aircraft path to a plain .txt file. Asks for filename."""
    if not waypoints:
        messagebox.showinfo("Save Waypoints", "No waypoints to save yet.")
        return

    default_name = simpledialog.askstring(
        "Save Waypoints",
        "Enter a file name for this path:",
        initialvalue="flight_path"
    )
    if not default_name:
        return

    if not default_name.lower().endswith(".txt"):
        default_name += ".txt"

    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        initialfile=default_name,
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Save Waypoints As"
    )
    if not path: return

    try:
        with open(path, "w") as f:
            f.write("# WAYPOINTS\n")
            for lat, lon in waypoints:
                f.write(f"WAYPOINT,{lat},{lon}\n")
        du_text.insert(tk.END, f"✔ Saved Waypoints to: {path.split('/')[-1]}\n")
    except Exception as e:
        messagebox.showerror("Save Error", str(e))


# ── REQ 6: Load ONLY waypoints (aircraft path) from a text file ──
def load_waypoints_excel():
    """Load Waypoint — reads the aircraft path from a plain .txt file and draws it on the map."""
    global flight_path

    path = filedialog.askopenfilename(
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Load Waypoints from Text File"
    )
    if not path: return

    try:
        with open(path, "r") as f:
            lines = f.readlines()
    except Exception as e:
        messagebox.showerror("Error", f"Could not open:\n{e}")
        return

    existing_waypoints = {(round(w[0], 6), round(w[1], 6)) for w in waypoints}
    loaded_count = 0

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(",")
        if parts[0] != "WAYPOINT" or len(parts) != 3:
            continue
        try:
            lat = float(parts[1])
            lon = float(parts[2])

            key = (round(lat, 6), round(lon, 6))
            if key in existing_waypoints:
                continue   # already on the map — don't add again

            waypoints.append((lat, lon))
            existing_waypoints.add(key)
            du_text.insert(tk.END, f"Loaded WP{len(waypoints)}: {lat}, {lon}\n")
            loaded_count += 1
        except Exception:
            pass

    redraw_wp_markers()
    if len(waypoints) >= 2:
        if flight_path:
            flight_path.delete()
        flight_path = map_widget.set_path(waypoints, color="#1a1a1a", width=2)

    update_wp_list()
    _autosave()

    if loaded_count == 0:
        du_text.insert(tk.END, "No new waypoints loaded (already on map or empty file).\n")
    else:
        du_text.insert(tk.END, f"✔ Loaded {loaded_count} waypoint(s) — path drawn on map.\n")

# =========================
# MAIN WINDOW INITIALIZATION
# =========================

root = tk.Tk()
root.withdraw()  # hide window until fully initialized to prevent flash
root.title("Aircraft Path Simulation in Enemy Zones")

# ── Set window/taskbar icon from embedded base64 data (fully offline,
# no external .ico file needed — works even without internet access) ──
try:
    _icon_bytes = base64.b64decode(APP_ICON_B64)
    _icon_tmp_path = os.path.join(tempfile.gettempdir(), "aircraft_sim_icon.ico")
    with open(_icon_tmp_path, "wb") as _f:
        _f.write(_icon_bytes)
    root.iconbitmap(_icon_tmp_path)
except Exception:
    pass

root.state("zoomed")

# ── CHANGE 3: Dark professional theme colours — modernized to match
# the refreshed main palette below (cooler steel-blue border, deeper
# base, cleaner accent green). ──
DARK_BG    = "#0A0E14"    # near-black background
PANEL_BG   = "#161B22"    # slightly lighter panel
HEADER_BG  = "#0A0E14"    # header strip
BORDER_COL = "#2E6FE0"    # steel-blue border accent
LABEL_FG   = "#8B95A1"    # muted cool-grey labels
VALUE_FG   = "#E8ECEF"    # soft off-white text
ACCENT1    = "#2ECC71"    # green (Add Enemy button)
ACCENT2    = "#2E6FE0"    # blue  (Add Waypoint / Path button)
ACCENT3    = "#4C8DFF"    # lighter blue (Start Flight)
INPUT_BG   = "#0A0E14"
INPUT_FG   = "#E8ECEF"
FONT_MONO  = ("Consolas", 9)
FONT_LABEL = ("Segoe UI", 9)
FONT_TITLE = ("Segoe UI", 10, "bold")

root.configure(bg=DARK_BG)

# ── Style ttk entries to match dark theme ──
style = ttk.Style()
style.theme_use("clam")
style.configure("Dark.TEntry",
    fieldbackground=INPUT_BG,
    foreground=INPUT_FG,
    background=INPUT_BG,
    insertcolor=INPUT_FG,
    bordercolor=BORDER_COL,
    lightcolor=BORDER_COL,
    darkcolor=BORDER_COL,
    relief="flat"
)
style.configure("TScrollbar",
    background=PANEL_BG,
    troughcolor=DARK_BG,
    bordercolor=DARK_BG,
    arrowcolor=LABEL_FG
)
style.configure("TCombobox",
    fieldbackground=INPUT_BG,
    background=PANEL_BG,
    foreground=INPUT_FG,
    selectbackground=INPUT_BG,
    selectforeground=INPUT_FG,
    arrowcolor=BORDER_COL
)
style.map("TCombobox",
    fieldbackground=[("readonly", INPUT_BG)],
    foreground=[("readonly", INPUT_FG)],
    selectbackground=[("readonly", INPUT_BG)],
    selectforeground=[("readonly", INPUT_FG)]
)

# ── Create icons (root must exist before ImageTk) ──
_aircraft_img_pil = make_aircraft_icon(size=32)   # raw PIL image for rotation
aircraft_icon     = ImageTk.PhotoImage(_aircraft_img_pil)  # default (north)
waypoint_dot      = make_waypoint_dot(size=14)
enemy_dot         = make_enemy_dot(size=12)
start_icon        = make_start_icon(size=28)
dest_icon         = make_dest_icon(size=28)

# ── Transparent 1px icon for text-only labels on map ──
blank_icon = ImageTk.PhotoImage(Image.new("RGBA", (1, 1), (0, 0, 0, 0)))

# =========================
# TOP BAR  — full width horizontal strip (REQ 7 + reference image)
# =========================
TOP_H = 0.06   # 6% — slightly taller so all top bar buttons visible

top_bar = tk.Frame(root, bg="#050a05", height=48)
top_bar.place(relx=0, rely=0, relwidth=1, relheight=TOP_H)
top_bar.pack_propagate(False)
top_bar.grid_propagate(False)

TOOLBAR_BTN_H = 30
TOOLBAR_PADX  = 12

# Two zones: left (title) and right (controls), laid out with grid so
# nothing overlaps or clips regardless of window width.
top_bar.columnconfigure(0, weight=1)   # title — takes remaining space
top_bar.columnconfigure(1, weight=0)   # controls — fixed, right-aligned
top_bar.rowconfigure(0, weight=1)

# ── Title (left) ──
tk.Label(top_bar, text="✈  AIRCRAFT PATH SIMULATION IN ENEMY ZONES",
         bg="#050a05", fg=BORDER_COL,
         font=("Courier", 10, "bold")).grid(row=0, column=0, sticky="w", padx=(14, 4))

# ── Controls container (right) — everything laid out with grid + uniform spacing ──
controls = tk.Frame(top_bar, bg="#050a05")
controls.grid(row=0, column=1, sticky="e", padx=(4, 14))

def _toolbar_sep(parent, col):
    tk.Frame(parent, bg="#2a3a2a", width=1).grid(row=0, column=col, sticky="ns", padx=TOOLBAR_PADX, pady=8)

col = 0

# Aircraft dropdown
tk.Label(controls, text="Aircraft:", bg="#050a05", fg=LABEL_FG,
         font=("Arial", 8)).grid(row=0, column=col, sticky="e", padx=(0, 4)); col += 1
aircraft_type = ttk.Combobox(controls,
    values=["F-22 Raptor","Su-30 MKI","Rafale","MiG-29","Tejas Mk2"],
    width=11, state="readonly", font=("Arial", 8))
aircraft_type.set("F-22 Raptor")
aircraft_type.grid(row=0, column=col, sticky="w", padx=(0, 0)); col += 1

_toolbar_sep(controls, col); col += 1

# Speed spinbox
tk.Label(controls, text="Speed:", bg="#050a05", fg=LABEL_FG,
         font=("Arial", 8)).grid(row=0, column=col, sticky="e", padx=(0, 4)); col += 1
speed_var = tk.IntVar(value=5)
tk.Spinbox(controls, from_=1, to=10, increment=1,
           textvariable=speed_var, width=5,
           bg=INPUT_BG, fg=INPUT_FG, buttonbackground="#0e0f0a",
           relief="flat", font=FONT_MONO
).grid(row=0, column=col, sticky="w"); col += 1

_toolbar_sep(controls, col); col += 1

# Zone r spinbox — given enough width for the full label + fixed input width
tk.Label(controls, text="Zone r (km):", bg="#050a05", fg=LABEL_FG,
         font=("Arial", 8)).grid(row=0, column=col, sticky="e", padx=(0, 6)); col += 1
zone_var = tk.IntVar(value=300)
tk.Spinbox(controls, from_=50, to=2000, increment=50,
           textvariable=zone_var, width=8,
           bg=INPUT_BG, fg=INPUT_FG, buttonbackground="#0e0f0a",
           relief="flat", font=FONT_MONO
).grid(row=0, column=col, sticky="w"); col += 1

_toolbar_sep(controls, col); col += 1

# ── Action buttons — equal height, evenly spaced ──
def _toolbar_btn(parent, col, text, cmd, bg):
    b = tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg="white", relief="flat",
                  font=("Segoe UI", 9, "bold"), cursor="hand2",
                  padx=10, height=1)
    b.grid(row=0, column=col, sticky="ew", padx=(0, 8), ipady=4)
    return b

btn_start = _toolbar_btn(controls, col, "▶ Start", start_simulation, "#15803D"); col += 1
btn_pause = _toolbar_btn(controls, col, "⏸ PAUSE", toggle_pause, "#D97706"); col += 1
_toolbar_btn(controls, col, "💾 Save Mission", save_data, "#1D4ED8"); col += 1
_toolbar_btn(controls, col, "📂 Load Mission", load_data, "#1D4ED8"); col += 1
_toolbar_btn(controls, col, "🗑 Reset", reset_all, "#991B1B"); col += 1

# =========================
# LEFT PANEL (MAP) — sits below top bar
# =========================

STATUS_BAR_H = 0.035   # thin strip, ~3.5% of window height

map_frame = tk.Frame(root, bg=DARK_BG, bd=0)
map_frame.place(relx=0, rely=TOP_H, relwidth=0.72, relheight=1 - TOP_H - STATUS_BAR_H)

map_widget = tkintermapview.TkinterMapView(
    map_frame,
    corner_radius=0
)
map_widget.pack(fill="both", expand=True)

# Center on India
map_widget.set_position(20.5937, 78.9629)
map_widget.set_zoom(5)

# ── REQ 4 & 6: register mouse click on map ──
map_widget.add_left_click_map_command(on_map_click)

# =========================
# BOTTOM STATUS BAR — military command console strip
# =========================
STATUS_BAR_H = 0.045   # slightly taller for a more substantial console feel

status_bar = tk.Frame(root, bg="#050a05", highlightthickness=1,
                       highlightbackground="#1f2a1f")
status_bar.place(relx=0, rely=1.0 - STATUS_BAR_H, relwidth=0.72, relheight=STATUS_BAR_H)
status_bar.pack_propagate(False)

# Top hairline accent (green) to separate console from the map above
tk.Frame(status_bar, bg="#22C55E", height=1).pack(fill="x", side="top")

console = tk.Frame(status_bar, bg="#050a05")
console.pack(fill="both", expand=True)

STAT_LBL_FG   = "#7C8A94"   # muted gray label
STAT_VAL_FG   = "#39FF6A"   # bright console-green value
STAT_LBL_FONT = ("Consolas", 8, "bold")
STAT_VAL_FONT = ("Consolas", 9, "bold")

def _console_field(parent, label_text, col):
    cell = tk.Frame(parent, bg="#050a05")
    cell.grid(row=0, column=col, sticky="nsew", padx=10)
    tk.Label(cell, text=label_text, bg="#050a05", fg=STAT_LBL_FG,
              font=STAT_LBL_FONT, anchor="w").pack(side="top", anchor="w")
    val = tk.Label(cell, text="--", bg="#050a05", fg=STAT_VAL_FG,
                    font=STAT_VAL_FONT, anchor="w")
    val.pack(side="top", anchor="w")
    return val

def _console_sep(parent, col):
    tk.Frame(parent, bg="#1f2a1f", width=1).grid(row=0, column=col, sticky="ns", pady=6)

# columns: field, sep, field, sep, ... , field, sep, STATUS(wide)
field_names = ["CURSOR", "ZOOM", "ROUTE", "SPEED", "TRAVELED", "WPS", "ENEMIES"]
n_fields    = len(field_names)
total_cols  = n_fields * 2 + 1   # fields + separators + final status block

for c in range(total_cols):
    weight = 0 if c % 2 == 1 else 1   # separators fixed width, fields flexible
    console.columnconfigure(c, weight=weight)
console.rowconfigure(0, weight=1)

status_cursor   = _console_field(console, "CURSOR",   0)
_console_sep(console, 1)
status_zoom     = _console_field(console, "ZOOM",     2)
_console_sep(console, 3)
status_route    = _console_field(console, "ROUTE",    4)
_console_sep(console, 5)
status_speed    = _console_field(console, "SPEED",    6)
_console_sep(console, 7)
status_traveled = _console_field(console, "TRAVELED", 8)
_console_sep(console, 9)
status_wps      = _console_field(console, "WPS",      10)
_console_sep(console, 11)
status_enemies  = _console_field(console, "ENEMIES",  12)
_console_sep(console, 13)

# ── Mission status indicator — dynamic SAFE / CAUTION / DANGER ──
status_cell = tk.Frame(console, bg="#050a05")
status_cell.grid(row=0, column=14, sticky="nsew", padx=(10, 14))
tk.Label(status_cell, text="MISSION STATUS", bg="#050a05", fg=STAT_LBL_FG,
          font=STAT_LBL_FONT, anchor="w").pack(side="top", anchor="w")
status_threat = tk.Label(status_cell, text="🟢 SAFE", bg="#050a05", fg="#22C55E",
                          font=("Consolas", 10, "bold"), anchor="w")
status_threat.pack(side="top", anchor="w")

_cursor_lat, _cursor_lon = None, None

def _on_map_motion(event):
    global _cursor_lat, _cursor_lon
    try:
        lat, lon = map_widget.convert_canvas_coordinate_to_decimal_coordinate(event.x, event.y)
        _cursor_lat, _cursor_lon = lat, lon
    except Exception:
        pass

try:    map_widget.canvas.bind("<Motion>", _on_map_motion, add="+")
except: pass

def _set_mission_status(level):
    """level: 'safe' | 'caution' | 'danger' — only touched by callers that
    know the current threat state; falls back to SAFE when idle."""
    if level == "danger":
        status_threat.config(text="🔴 DANGER", fg="#EF4444")
    elif level == "caution":
        status_threat.config(text="🟠 CAUTION", fg="#F59E0B")
    else:
        status_threat.config(text="🟢 SAFE", fg="#22C55E")

def update_status_bar():
    if _cursor_lat is not None:
        status_cursor.config(text=f"{_cursor_lat:.3f}, {_cursor_lon:.3f}")
    try:    status_zoom.config(text=f"{map_widget.zoom:.0f}")
    except: pass
    status_wps.config(text=f"{len(waypoints)}")
    status_enemies.config(text=f"{len(enemy_data_store)}")
    total_km = sum(haversine_km(*waypoints[i], *waypoints[i+1])
                   for i in range(len(waypoints) - 1))
    status_route.config(text=f"{total_km:.0f} km")
    try:    status_speed.config(text=f"{speed_var.get()}/10")
    except: pass
    status_traveled.config(text=f"{distance_traveled_km:.0f} km")
    if live_ac_lat is None:
        _set_mission_status("safe")
    root.after(500, update_status_bar)

root.after(600, update_status_bar)

def _on_map_motion(event):
    global _cursor_lat, _cursor_lon
    try:
        lat, lon = map_widget.convert_canvas_coordinate_to_decimal_coordinate(event.x, event.y)
        _cursor_lat, _cursor_lon = lat, lon
    except Exception:
        pass

try:    map_widget.canvas.bind("<Motion>", _on_map_motion, add="+")
except: pass

def update_status_bar():
    if _cursor_lat is not None:
        status_cursor.config(text=f"Cursor: {_cursor_lat:.3f},{_cursor_lon:.3f}")
    try:    status_zoom.config(text=f"Zoom: {map_widget.zoom:.0f}")
    except: pass
    status_wps.config(text=f"WPs: {len(waypoints)}")
    status_enemies.config(text=f"Enemies: {len(enemy_data_store)}")
    total_km = sum(haversine_km(*waypoints[i], *waypoints[i+1])
                   for i in range(len(waypoints) - 1))
    status_route.config(text=f"Route: {total_km:.0f}km")
    try:    status_speed.config(text=f"Speed: {speed_var.get()}")
    except: pass
    status_traveled.config(text=f"Traveled: {distance_traveled_km:.0f}km")
    if live_ac_lat is None:
        status_threat.config(text="● READY", fg="#22C55E")
    root.after(500, update_status_bar)

root.after(600, update_status_bar)

# =========================
# COLOUR PALETTE (Military Dark Theme — modernized)
# Deeper base contrast, cooler steel-blue borders instead of flat grey,
# a slightly desaturated signal-green accent, and a warmer amber for
# secondary alerts. Every widget below references these names, so the
# whole app repaints from this one block without any layout changes.
# =========================
BG       = "#0A0E14"    # deeper near-black base
CARD     = "#161B22"    # cool dark card surface
ENTRY_BG = "#1C232C"    # slightly lifted input surface
ACCENT   = "#2ECC71"    # cleaner signal green
TEXT_COL = "#E8ECEF"    # softer off-white (less glare than pure white)
BORDER   = "#2A3441"    # cool steel-blue border instead of flat grey
BLUE_BTN = "#2563EB"
GRAY_BTN = "#3B4552"
RED_BTN  = "#B91C1C"
FONT_LBL = ("Segoe UI", 9)
FONT_ENT = ("Segoe UI", 10)
FONT_TTL = ("Segoe UI", 10, "bold")
FONT_LST = ("Consolas", 9)
FONT_BTN = ("Segoe UI", 9, "bold")
BTN_PADY = 9
CARD_PAD = 12

# ── Helper: card frame ──
def card(parent, title=None):
    outer = tk.Frame(parent, bg=BORDER, padx=1, pady=1)
    outer.pack(fill="x", padx=CARD_PAD, pady=(0, 12))
    inner = tk.Frame(outer, bg=CARD, padx=CARD_PAD, pady=CARD_PAD)
    inner.pack(fill="both", expand=True)
    if title:
        tk.Label(inner, text=title.upper(), bg=CARD, fg=ACCENT,
                 font=FONT_TTL, anchor="w").pack(fill="x", pady=(0, 8))
    return inner

def row_label(parent, text):
    tk.Label(parent, text=text, bg=CARD, fg="#B4BCC8",
             font=FONT_LBL, anchor="w").pack(fill="x")

def styled_entry(parent, var=None):
    kw = dict(bg=ENTRY_BG, fg=TEXT_COL, insertbackground=TEXT_COL,
              relief="flat", font=FONT_ENT, bd=6,
              highlightthickness=1, highlightbackground=BORDER,
              highlightcolor=ACCENT)
    if var:
        kw["textvariable"] = var
    e = tk.Entry(parent, **kw)
    e.pack(fill="x", pady=(2, 8), ipady=5)
    return e

def styled_spinbox(parent, from_, to, inc, fmt="%.4f"):
    s = tk.Spinbox(parent, from_=from_, to=to, increment=inc, format=fmt,
                   bg=ENTRY_BG, fg=TEXT_COL, buttonbackground=CARD,
                   insertbackground=TEXT_COL, relief="flat", font=FONT_ENT,
                   bd=6, highlightthickness=1,
                   highlightbackground=BORDER, highlightcolor=ACCENT)
    s.pack(fill="x", pady=(2, 8), ipady=5)
    return s

def btn(parent, text, cmd, bg, full=True):
    b = tk.Button(parent, text=text, command=cmd,
                  bg=bg, fg="white", relief="flat",
                  font=FONT_BTN,
                  cursor="hand2", bd=0,
                  activebackground=bg, activeforeground="white",
                  padx=10, pady=BTN_PADY,
                  highlightthickness=0)
    if full:
        b.pack(fill="x", pady=(6, 0))
    return b

def row2_btn(parent, items):
    """2-column, EQUAL-WIDTH button row. items = [(text,cmd,bg), ...]"""
    f = tk.Frame(parent, bg=CARD)
    f.pack(fill="x", pady=(6, 0))
    f.columnconfigure(0, weight=1, uniform="row2")
    f.columnconfigure(1, weight=1, uniform="row2")
    for i, (txt, cmd, bg) in enumerate(items):
        tk.Button(f, text=txt, command=cmd,
                  bg=bg, fg="white", relief="flat",
                  font=FONT_BTN,
                  cursor="hand2", bd=0,
                  activebackground=bg, activeforeground="white",
                  padx=6, pady=BTN_PADY,
                  highlightthickness=0
        ).grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 5, 0))
    return f

# =========================
# RIGHT PANEL CONTAINER (scrollable, top 50%)
# =========================
cp_outer = tk.Frame(root, bg=BG, bd=0)
cp_outer.place(relx=0.72, rely=TOP_H, relwidth=0.28, relheight=0.50)

cp_canvas   = tk.Canvas(cp_outer, bg=BG, highlightthickness=0)
cp_scrollbar = ttk.Scrollbar(cp_outer, orient="vertical", command=cp_canvas.yview)
cp_canvas.configure(yscrollcommand=cp_scrollbar.set)
cp_scrollbar.pack(side="right", fill="y")
cp_canvas.pack(side="left", fill="both", expand=True)

control_frame = tk.Frame(cp_canvas, bg=BG)
cp_window = cp_canvas.create_window((0, 0), window=control_frame, anchor="nw")

def _cp_on_frame_configure(e):
    cp_canvas.configure(scrollregion=cp_canvas.bbox("all"))
def _cp_on_canvas_configure(e):
    cp_canvas.itemconfig(cp_window, width=e.width)

control_frame.bind("<Configure>", _cp_on_frame_configure)
cp_canvas.bind("<Configure>",     _cp_on_canvas_configure)

def _cp_mousewheel(e):
    cp_canvas.yview_scroll(int(-1*(e.delta/120)), "units")
cp_canvas.bind("<Enter>", lambda e: cp_canvas.bind_all("<MouseWheel>", _cp_mousewheel))
cp_canvas.bind("<Leave>", lambda e: cp_canvas.unbind_all("<MouseWheel>"))

# top spacer
tk.Frame(control_frame, bg=BG, height=6).pack(fill="x")

# =========================
# CARD 1 — ADD ENEMY ZONE
# =========================
c1 = card(control_frame, "Add Enemy Zone")

row_label(c1, "Enemy ID")
enemy_id = tk.Entry(c1, bg=ENTRY_BG, fg=TEXT_COL, insertbackground=TEXT_COL,
                    relief="flat", font=FONT_ENT, bd=6,
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=ACCENT)
enemy_id.pack(fill="x", pady=(2, 6), ipady=4)

# Lat / Lon side by side
latlon_f = tk.Frame(c1, bg=CARD)
latlon_f.pack(fill="x", pady=(0, 8))

ll = tk.Frame(latlon_f, bg=CARD)
ll.grid(row=0, column=0, sticky="ew", padx=(0, 5))
tk.Label(ll, text="Lat", bg=CARD, fg="#9CA3AF", font=FONT_LBL, anchor="w").pack(fill="x")
latitude = tk.Spinbox(ll, from_=-90, to=90, increment=0.5, format="%.4f",
    bg=ENTRY_BG, fg=TEXT_COL, buttonbackground=CARD,
    insertbackground=TEXT_COL, relief="flat", font=FONT_ENT,
    bd=6, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
latitude.pack(fill="x", ipady=4)
latitude.delete(0, tk.END); latitude.insert(0, "20.0000")

lr = tk.Frame(latlon_f, bg=CARD)
lr.grid(row=0, column=1, sticky="ew", padx=(5, 0))
tk.Label(lr, text="Lon", bg=CARD, fg="#B4BCC8", font=FONT_LBL, anchor="w").pack(fill="x")
longitude = tk.Spinbox(lr, from_=-180, to=180, increment=0.5, format="%.4f",
    bg=ENTRY_BG, fg=TEXT_COL, buttonbackground=CARD,
    insertbackground=TEXT_COL, relief="flat", font=FONT_ENT,
    bd=6, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
longitude.pack(fill="x", ipady=5)
longitude.delete(0, tk.END); longitude.insert(0, "78.0000")

latlon_f.columnconfigure(0, weight=1)
latlon_f.columnconfigure(1, weight=1)

# Symbol / Range side by side
sr_f = tk.Frame(c1, bg=CARD)
sr_f.pack(fill="x", pady=(0, 6))

sl = tk.Frame(sr_f, bg=CARD)
sl.grid(row=0, column=0, sticky="ew", padx=(0, 3))
tk.Label(sl, text="Symbol", bg=CARD, fg="#9CA3AF", font=FONT_LBL, anchor="w").pack(fill="x")
symbol_values = [str(i) for i in range(10)] + [chr(c) for c in range(65, 91)]
enemy_symbol = ttk.Combobox(sl, values=symbol_values, font=FONT_ENT, state="readonly")
enemy_symbol.set("0")
enemy_symbol.pack(fill="x", ipady=3)

sr = tk.Frame(sr_f, bg=CARD)
sr.grid(row=0, column=1, sticky="ew", padx=(3, 0))
tk.Label(sr, text="Range (km)", bg=CARD, fg="#9CA3AF", font=FONT_LBL, anchor="w").pack(fill="x")
enemy_range = tk.Spinbox(sr, from_=10, to=2000, increment=10, format="%.1f",
    bg=ENTRY_BG, fg=TEXT_COL, buttonbackground=CARD,
    insertbackground=TEXT_COL, relief="flat", font=FONT_ENT,
    bd=6, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
enemy_range.pack(fill="x", ipady=4)
enemy_range.delete(0, tk.END); enemy_range.insert(0, "100.0")

sr_f.columnconfigure(0, weight=1)
sr_f.columnconfigure(1, weight=2)

def save_enemies():
    """Save Enemies — writes ONLY enemy data (ID, Symbol, Lat, Lon, Range) to a plain .txt file."""
    if not enemy_data_store:
        messagebox.showinfo("Save Enemies", "No enemy zones to save yet.")
        return

    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        title="Save Enemies As"
    )
    if not path: return

    try:
        with open(path, "w") as f:
            f.write("# ENEMIES\n")
            for item in enemy_data_store:
                sym = item[4] if len(item) > 4 else "0"
                f.write(f"ENEMY,{item[0]},{item[1]},{item[2]},{item[3]},{sym}\n")
        du_text.insert(tk.END, f"✔ Saved Enemies to: {path.split('/')[-1]}\n")
    except Exception as e:
        messagebox.showerror("Save Error", str(e))


# Buttons
btn(c1, "+ Add Enemy Zone", add_enemy, ACCENT)
row2_btn(c1, [("📂 Load Enemy", load_enemy_excel, BLUE_BTN),
              ("💾 Save Enemies", save_enemies, BLUE_BTN)])
btn_mouse_enemy = btn(c1, "🖱 Place on Map", lambda: set_mouse_mode("enemy" if mouse_mode != "enemy" else "none"), GRAY_BTN)

# =========================
# CARD 2 — ADD WAYPOINT
# =========================
c2 = card(control_frame, "Add Waypoint")

wl_f = tk.Frame(c2, bg=CARD)
wl_f.pack(fill="x", pady=(0, 6))

wll = tk.Frame(wl_f, bg=CARD)
wll.grid(row=0, column=0, sticky="ew", padx=(0, 3))
tk.Label(wll, text="Lat", bg=CARD, fg="#9CA3AF", font=FONT_LBL, anchor="w").pack(fill="x")
aircraft_latitude = tk.Spinbox(wll, from_=-90, to=90, increment=0.5, format="%.4f",
    bg=ENTRY_BG, fg=TEXT_COL, buttonbackground=CARD,
    insertbackground=TEXT_COL, relief="flat", font=FONT_ENT,
    bd=6, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
aircraft_latitude.pack(fill="x", ipady=4)
aircraft_latitude.delete(0, tk.END); aircraft_latitude.insert(0, "20.0000")

wlr = tk.Frame(wl_f, bg=CARD)
wlr.grid(row=0, column=1, sticky="ew", padx=(3, 0))
tk.Label(wlr, text="Lon", bg=CARD, fg="#9CA3AF", font=FONT_LBL, anchor="w").pack(fill="x")
aircraft_longitude = tk.Spinbox(wlr, from_=-180, to=180, increment=0.5, format="%.4f",
    bg=ENTRY_BG, fg=TEXT_COL, buttonbackground=CARD,
    insertbackground=TEXT_COL, relief="flat", font=FONT_ENT,
    bd=6, highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
aircraft_longitude.pack(fill="x", ipady=4)
aircraft_longitude.delete(0, tk.END); aircraft_longitude.insert(0, "78.0000")

wl_f.columnconfigure(0, weight=1)
wl_f.columnconfigure(1, weight=1)

btn(c2, "+ Add Waypoint", add_checkpoint, ACCENT)
# ── REQ 6: Save Waypoint / Load Waypoint buttons ──
row2_btn(c2, [("💾 Save Waypoint", save_waypoints_excel, BLUE_BTN),
              ("📂 Load Waypoint", load_waypoints_excel, BLUE_BTN)])
btn_mouse_wp = btn(c2, "🖱 Click Map to Add WP",
                   lambda: set_mouse_mode("waypoint" if mouse_mode != "waypoint" else "none"),
                   GRAY_BTN)

# =========================
# DISPLAY UNIT  — Detection Status only (log panel hidden per request)
# (Waypoint list / Enemy Zones list panels removed earlier. The DU log
# widget is kept alive — many functions across the app call
# du_text.insert(...) as their logging mechanism — but it is not packed
# into the visible layout, so nothing shows on screen and no other code
# has to change.)
# =========================
du_frame = tk.Frame(root, bg=BG, bd=0)
du_frame.place(
    relx=0.72,
    rely=TOP_H + 0.50,
    relwidth=0.28,
    relheight=1.0 - TOP_H - 0.50
)

# Top accent — slightly thicker, gradient-style double line for a more
# "console" look than a single flat bar.
tk.Frame(du_frame, bg=ACCENT, height=2).pack(fill="x")
tk.Frame(du_frame, bg="#0f2a1a", height=1).pack(fill="x")

# ── DU header ──
du_header = tk.Frame(du_frame, bg=BG)
du_header.pack(fill="x", padx=10, pady=(8, 2))
tk.Label(du_header, text="DISPLAY UNIT", bg=BG, fg=ACCENT,
         font=("Segoe UI", 10, "bold")).pack(side="left")
tk.Label(du_header, text="● LIVE", bg=BG, fg="#39FF6A",
         font=("Consolas", 8, "bold")).pack(side="right")

# ── DU log — kept as a live (but hidden/unpacked) widget so every
# existing du_text.insert(...) call across the app keeps working
# exactly as before. It is intentionally never .pack()'d, so it never
# renders. ──
du_text = tk.Text(du_frame, bg="#080c08", fg="#39FF6A",
    insertbackground=TEXT_COL, font=("Consolas", 9),
    relief="flat", padx=8, pady=6, bd=0, height=4,
    wrap="word")
# NOTE: no .pack() call here on purpose — this keeps du_text hidden.

# ── Live Detection Status — modernized card with larger, clearer
# value type and a coloured left accent strip per row. Now takes the
# full remaining DU height since the log panel is hidden. ──
status_card_outer = tk.Frame(du_frame, bg=BORDER, padx=1, pady=1)
status_card_outer.pack(fill="both", expand=True, padx=8, pady=(4, 10))
status_card = tk.Frame(status_card_outer, bg=CARD, padx=14, pady=14)
status_card.pack(fill="both", expand=True)

du_hdr_row = tk.Frame(status_card, bg=CARD)
du_hdr_row.pack(fill="x", pady=(0, 10))
tk.Label(du_hdr_row, text="DETECTION STATUS", bg=CARD, fg=ACCENT,
         font=FONT_TTL, anchor="w").pack(side="left")

def _stat_row(parent, label, accent="#3A4452"):
    row_outer = tk.Frame(parent, bg=CARD)
    row_outer.pack(fill="x", pady=4)
    tk.Frame(row_outer, bg=accent, width=3).pack(side="left", fill="y", padx=(0, 8))
    inner = tk.Frame(row_outer, bg=CARD)
    inner.pack(side="left", fill="x", expand=True)
    tk.Label(inner, text=label, bg=CARD, fg="#6B7280",
              font=("Segoe UI", 8), anchor="w").pack(fill="x")
    v = tk.Label(inner, text="—", bg=CARD, fg=TEXT_COL,
                 font=("Consolas", 12, "bold"), anchor="w")
    v.pack(fill="x")
    return v

du_dist_val   = _stat_row(status_card, "DISTANCE",  accent="#22C55E")
du_bear_val   = _stat_row(status_card, "BEARING",   accent="#22C55E")
du_dir_val    = _stat_row(status_card, "DIRECTION", accent="#22C55E")
du_stat_val   = _stat_row(status_card, "STATUS",    accent="#EF4444")

# ── Waypoint/Enemy listboxes are no longer shown in the UI, but other
# parts of the app (add_checkpoint, add_enemy, load/reset flows) still
# call update_wp_list()/update_enemy_list() as part of normal logic.
# Keep them as safe no-ops so nothing else in the file has to change. ──
def update_wp_list():
    pass

def update_enemy_list():
    pass


# =========================
# RADAR — drawn directly on the map's own canvas so it sits as a real,
# see-through HUD overlay on top of the map tiles (no opaque widget
# rectangle sitting over the map). Docked to the bottom-right corner of
# the map, flush against the control-panel edge, above the status bar.
# =========================
_THREAT_SHAPES = ["▲", "◆", "●", "■", "★"]

RADAR_TAG    = "radar_hud"      # tag applied to every item we draw
RADAR_W      = 250              # fixed HUD footprint (px)
RADAR_H      = 320
RADAR_MARGIN = 14               # gap from map's right/bottom edges

radar_canvas = map_widget.canvas   # draw straight onto the map's canvas
radar_canvas.bind("<Configure>",
    lambda e: draw_radar(live_ac_lat, live_ac_lon), add="+")

# Hidden label widgets (referenced by reset_all / update_alert_panel) —
# not shown on screen, kept only so other code that .config()'s them
# keeps working; parented to an unplaced frame so they take up no space.
_hidden_radar_widgets = tk.Frame(root)
threat_label = tk.Label(_hidden_radar_widgets, text="RADAR\nALERT : 0 DETECTED",
    bg=BG, fg="#00cc00", font=("Consolas", 7, "bold"))
threat_list_text = tk.Text(_hidden_radar_widgets, bg=BG, fg="#ff6644",
    font=("Consolas", 7), relief="flat", bd=0, height=3,
    highlightthickness=0, state="disabled")

radar_sweep_angle = 0

def draw_radar(ac_lat=None, ac_lon=None):
    """
    Circular military radar DU, drawn as a transparent overlay directly on
    the map canvas (bottom-right corner, beside the control panel).
    - Aircraft fixed at centre, always pointing "up" (north); enemies are
      plotted at their bearing relative to the aircraft's real heading
    - Only enemies INSIDE zone_var range shown
    - Each enemy gets own colour + symbol label [sym]
    - Dynamic rings from zone_var (inner=1/3, mid=2/3, outer=full)
    - N/E/S/W compass labels
    - Smooth sweep with fading trail
    - Alert + threat list drawn BELOW the circle on canvas
    """
    global radar_sweep_angle

    # Clear only our own overlay items — never touch the map's own tiles.
    radar_canvas.delete(RADAR_TAG)

    # Only show radar once at least 2 waypoints exist
    if len(waypoints) < 2:
        return

    _hud_before = set(radar_canvas.find_all())

    map_w = max(radar_canvas.winfo_width(),  RADAR_W + 40)
    map_h = max(radar_canvas.winfo_height(), RADAR_H + 40)

    # Fixed HUD footprint, docked to the bottom-right corner of the map —
    # right up against the control panel, sitting just above the status bar.
    W = RADAR_W
    H = RADAR_H
    ox = map_w - W - RADAR_MARGIN
    oy = map_h - H - RADAR_MARGIN

    # ── Reserve bottom area for alert panel ──
    alert_h  = 60
    circle_H = H - alert_h
    R        = min(W, circle_H) // 2 - 8
    cx       = ox + W // 2
    cy       = oy + circle_H // 2

    # ── "Background" — no solid fill. This is a true overlay on the map
    # canvas, so a solid disc would just paint over the map underneath it.
    # A light stipple gives just enough contrast for the HUD lines/text to
    # stay readable while the map still shows through clearly.
    radar_canvas.create_oval(cx-R, cy-R, cx+R, cy+R,
                             fill="#000000", stipple="gray25", outline="")

    # ── Glowing outer border (3 rings for glow effect) ──
    radar_canvas.create_oval(cx-R-4, cy-R-4, cx+R+4, cy+R+4,
                             outline="#003300", width=1)
    radar_canvas.create_oval(cx-R-2, cy-R-2, cx+R+2, cy+R+2,
                             outline="#00aa44", width=1)
    radar_canvas.create_oval(cx-R,   cy-R,   cx+R,   cy+R,
                             outline="#22C55E", width=2)

    # ── Dynamic range rings from Zone r spinbox ──
    try:
        max_km = max(50, int(zone_var.get()))
    except Exception:
        max_km = 300

    ring_defs = [
        (1/3, "#003300", int(max_km * 1/3)),
        (2/3, "#004400", int(max_km * 2/3)),
        (1.0, "#005500", max_km),
    ]
    for frac, col, km_val in ring_defs:
        r = int(R * frac)
        radar_canvas.create_oval(cx-r, cy-r, cx+r, cy+r,
                                 outline=col, width=1)
        radar_canvas.create_text(cx + r - 4, cy - 6,
                                 text=f"{km_val}km",
                                 fill="#006600", font=("Consolas",5),
                                 anchor="e")

    # ── Crosshair axes ──
    radar_canvas.create_line(cx-R, cy, cx+R, cy, fill="#002800", width=1)
    radar_canvas.create_line(cx, cy-R, cx, cy+R, fill="#002800", width=1)

    # ── N E S W compass labels (not quadrant numbers) ──
    off = R - 10
    for lbl, dx, dy in [("N",0,-off),("E",off,0),("S",0,off),("W",-off,0)]:
        radar_canvas.create_text(cx+dx, cy+dy, text=lbl,
                                 fill="#00ff88", font=("Consolas",7,"bold"))

    # ── Aircraft at centre — ALWAYS points north (north-up display) ──
    # Pulsing glow ring
    pulse = 3 + 2 * abs(math.sin(math.radians(radar_sweep_angle * 3)))
    radar_canvas.create_oval(cx-pulse-6, cy-pulse-6,
                             cx+pulse+6, cy+pulse+6,
                             outline="#00aaff", width=1)

    # Aircraft chevron — fixed heading-up (north), never rotates, regardless
    # of the aircraft's real waypoint-derived heading. Enemy/other symbols
    # are plotted using RELATIVE bearing (see below) so the geometry stays
    # correct against this fixed, north-facing ownship icon even as the
    # aircraft turns from leg to leg.
    ac_pts = [cx, cy-8, cx-5, cy+5, cx, cy+2, cx+5, cy+5]
    radar_canvas.create_polygon(*ac_pts, fill="#00ddff", outline="white", width=1)

    # ── RADAR title at top ──
    radar_canvas.create_text(cx, cy-R+8, text="RADAR",
                             fill="#00aa00", font=("Consolas",6,"bold"))

    # ── Enemy blips — only enemies INSIDE zone_var range ──
    detected_list = []
    if ac_lat is not None and ac_lon is not None:
        detected_list = update_display_unit(ac_lat, ac_lon)[:10]
        refresh_enemy_highlights([e[0] for e in detected_list])

        for name, sym, elat, elon, dist, bearing, direction, rng, status in detected_list:
            # NOTE: detected_list already only contains enemies whose zone
            # the aircraft has entered (dist <= enemy's own rng, enforced in
            # update_display_unit). We deliberately do NOT re-filter by the
            # radar's display range (max_km / "Zone r") here — an enemy
            # whose zone has been entered must always appear, even if that
            # distance exceeds the current radar dial range. In that case we
            # just clamp its blip to the edge of the radar circle instead of
            # dropping it.
            #
            # RELATIVE bearing placement — the ownship icon is fixed
            # pointing straight up ("north") on this display and never
            # rotates, even though the aircraft's real-world heading changes
            # from leg to leg based on the waypoints. To keep the geometry
            # correct against that fixed ownship icon, every enemy's angle
            # is plotted relative to the aircraft's current heading
            # (true bearing to enemy minus aircraft heading), not as a raw
            # compass bearing. So as the aircraft turns onto a new leg, the
            # enemy symbols swing around the fixed, up-pointing ownship to
            # reflect the new relative geometry, exactly like a heading-up
            # radar display.
            rel_bearing = (bearing - live_ac_heading) % 360
            r_px  = min(R-8, int((dist / max_km) * R))
            bx    = cx + r_px * math.cos(math.radians(rel_bearing - 90))
            by    = cy + r_px * math.sin(math.radians(rel_bearing - 90))
            color = get_enemy_color(name)
            # LOCKED = bigger symbol
            fsize = 9 if status == "LOCKED" else 7

            # Only the symbol marks the enemy location — no backdrop
            # shape, no distance text.
            radar_canvas.create_text(bx, by, text=f"{sym}",
                                     fill=color, font=("Consolas", fsize, "bold"))

    # ── Update DU status card ──
    # ---- Detection Status ----
    if enemy_data_store and ac_lat is not None and ac_lon is not None:

        nearest = None
        min_dist = 999999

        for enemy in enemy_data_store:

            name = enemy[0]
            elat = enemy[1]
            elon = enemy[2]
            rng  = enemy[3]

            dist = haversine_km(ac_lat, ac_lon, elat, elon)

            if dist < min_dist:
                min_dist = dist
                bearing = bearing_between(ac_lat, ac_lon, elat, elon)

                nearest = (
                    dist,
                    bearing,
                    get_direction(bearing),
                    "DETECTED" if dist <= rng else "SAFE"
                )

        if nearest:

            colour = "#EF4444" if nearest[3] == "DETECTED" else "#22C55E"

            du_dist_val.config(text=f"{nearest[0]:.0f} km", fg=colour)
            du_bear_val.config(text=f"{nearest[1]:.0f}°", fg=colour)
            du_dir_val.config(text=nearest[2], fg=colour)
            du_stat_val.config(text=nearest[3], fg=colour)

    else:

        du_dist_val.config(text="—", fg=TEXT_COL)
        du_bear_val.config(text="—", fg=TEXT_COL)
        du_dir_val.config(text="—", fg=TEXT_COL)
        du_stat_val.config(text="NO ENEMIES", fg="#22C55E")

    # ── Alert panel drawn BELOW the circle, on the same canvas ──
    _draw_alert_below(detected_list, cx, cy, R, W, H, alert_h)

    # ── Tag every item we just drew as part of the HUD, then raise the
    # whole overlay above the map tiles. Tiles get redrawn (and re-stacked
    # on top) whenever the map is panned/zoomed, so re-raising on every
    # frame keeps the radar visible instead of getting buried underneath. ──
    _hud_after = set(radar_canvas.find_all())
    for _iid in (_hud_after - _hud_before):
        radar_canvas.addtag_withtag(RADAR_TAG, _iid)
    radar_canvas.tag_raise(RADAR_TAG)


def _draw_alert_below(detected_list, cx, cy, R, W, H, alert_h):
    """Draw RADAR / ALERT : N DETECTED + threat list below the circle."""
    n      = len(detected_list)
    top_y  = cy + R + 6
    col_hd = "#ff2200" if n else "#22C55E"

    # ── Faint backing panel (stippled, not solid) so the text stays
    # legible over whatever map terrain happens to be underneath it. ──
    n_shown  = min(n, 4)
    block_h  = 22 + n_shown * 18 + 6
    half_w   = W // 2 - 6
    radar_canvas.create_rectangle(
        cx - half_w, top_y - 8, cx + half_w, top_y - 8 + block_h,
        fill="#000000", stipple="gray25", outline="")

    # ── RADAR / ALERT header ──
    alert_text = f"ALERT : {n} DETECTED" if n else "SAFE"

    radar_canvas.create_text(cx, top_y,
        text="RADAR",
        fill="#00aa00", font=("Consolas", 6, "bold"))
    radar_canvas.create_text(cx, top_y + 10,
        text=alert_text,
        fill=col_hd, font=("Consolas", 6, "bold"))

    # ── Threat list — shape + name + dist + direction + status ──
    line_y = top_y + 22
    for name, sym, elat, elon, dist, bearing, direction, rng, status in detected_list[:4]:
        color = get_enemy_color(name)
        shape = _THREAT_SHAPES[abs(hash(name)) % len(_THREAT_SHAPES)]
        # Line 1: shape + name
        radar_canvas.create_text(cx, line_y,
            text=f"{shape} Threat {name}  [{sym}]",
            fill=color, font=("Consolas", 6, "bold"))
        # Line 2: dist + dir + status (smaller)
        radar_canvas.create_text(cx, line_y + 8,
            text=f"{dist:.0f}km  {direction}  {status}",
            fill=color, font=("Consolas", 5))
        line_y += 18

    # ── Update hidden widgets + status bar ──
    threat_list_text.config(state="normal")
    threat_list_text.delete("1.0", tk.END)
    for name, sym, elat, elon, dist, bearing, direction, rng, status in detected_list[:4]:
        color = get_enemy_color(name)
        shape = _THREAT_SHAPES[abs(hash(name)) % len(_THREAT_SHAPES)]
        threat_list_text.insert(tk.END,
            f"{shape} Threat {name}  {status}  {dist:.0f}km {direction}\n")
    threat_list_text.config(state="disabled")

    if detected_list:
        status_threat.config(text=f"⚠ THREAT x{n}", fg="#ff2200")
    else:
        status_threat.config(text="● SAFE", fg="#22C55E")


def update_alert_panel(detected_list, cx, cy, R, W, H):
    """Kept for backward compatibility — delegates to _draw_alert_below."""
    _draw_alert_below(detected_list, cx, cy, R, W, H, 60)


def animate_radar():
    global radar_sweep_angle

    radar_sweep_angle = (radar_sweep_angle + 3) % 360

    if live_ac_lat is not None:

        detected = update_display_unit(
            live_ac_lat,
            live_ac_lon
        )

        draw_radar(
            live_ac_lat,
            live_ac_lon
        )

    else:

        draw_radar()

    root.after(80, animate_radar)

def _start_radar():
    root.update_idletasks()
    draw_radar()
    root.after(80, animate_radar)

root.after(300, _start_radar)


aircraft_type.bind("<<ComboboxSelected>>", on_aircraft_change)

root.deiconify()  # reveal window now that everything is initialized
root.mainloop()