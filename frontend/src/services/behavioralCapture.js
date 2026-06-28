/**
 * Behavioral capture service
 * ---------------------------
 * Tracks keystroke and mouse dynamics while the user interacts with
 * the app and produces a 10-element feature vector that matches the
 * backend's Random Forest model.
 *
 * Features:
 *   dwell_time, flight_time, typing_speed, key_hold_time, typing_rhythm,
 *   mouse_speed, mouse_acceleration, click_frequency, scroll_frequency,
 *   movement_pattern
 */

class BehavioralCapture {
  constructor() {
    this.reset();
  }

  reset() {
    // keystroke state
    this.keyDownTimestamps = {};
    this.flightTimes = [];
    this.dwellTimes = [];
    this.keySequence = [];

    // mouse state
    this.mousePositions = [];
    this.mouseSpeeds = [];
    this.clickTimestamps = [];
    this.scrollTimestamps = [];

    // session timing
    this.sessionStart = performance.now();
    this.lastKeyUpTime = null;
    this.totalKeys = 0;

    // listeners bound flag
    this._bound = false;

    // accumulator callback
    this._onUpdate = null;
  }

  setUpdateCallback(cb) {
    this._onUpdate = cb;
  }

  attach() {
    if (this._bound) return;
    document.addEventListener("keydown", this._onKeyDown, true);
    document.addEventListener("keyup",   this._onKeyUp,   true);
    document.addEventListener("mousemove", this._onMouseMove, true);
    document.addEventListener("click",     this._onClick,     true);
    document.addEventListener("scroll",    this._onScroll,    true);
    this._bound = true;
  }

  detach() {
    document.removeEventListener("keydown", this._onKeyDown, true);
    document.removeEventListener("keyup",   this._onKeyUp,   true);
    document.removeEventListener("mousemove", this._onMouseMove, true);
    document.removeEventListener("click",     this._onClick,     true);
    document.removeEventListener("scroll",    this._onScroll,    true);
    this._bound = false;
  }

  // ---- keystroke handlers ---------------------------------------------
  _onKeyDown = (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
      const now = performance.now();
      this.keyDownTimestamps[e.key] = now;
      this.keySequence.push({ key: e.key, t: now });

      if (this.lastKeyUpTime !== null) {
        const flight = now - this.lastKeyUpTime;
        if (flight < 1000) this.flightTimes.push(flight);
      }
      this._emit();
    }
  };

  _onKeyUp = (e) => {
    if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") {
      const now = performance.now();
      const down = this.keyDownTimestamps[e.key];
      if (down) {
        const dwell = now - down;
        if (dwell < 1000) this.dwellTimes.push(dwell);
        delete this.keyDownTimestamps[e.key];
      }
      this.lastKeyUpTime = now;
      this.totalKeys += 1;
      this._emit();
    }
  };

  // ---- mouse handlers --------------------------------------------------
  _onMouseMove = (e) => {
    const now = performance.now();
    const pos = { x: e.clientX, y: e.clientY, t: now };
    const last = this.mousePositions[this.mousePositions.length - 1];
    this.mousePositions.push(pos);
    if (this.mousePositions.length > 200) this.mousePositions.shift();

    if (last) {
      const dt = (now - last.t) / 1000;
      if (dt > 0.005 && dt < 1) {
        const dx = pos.x - last.x;
        const dy = pos.y - last.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        const speed = dist / dt;     // px/sec
        this.mouseSpeeds.push(speed);
        if (this.mouseSpeeds.length > 100) this.mouseSpeeds.shift();
      }
    }
    if (this.mousePositions.length % 10 === 0) this._emit();
  };

  _onClick = () => {
    this.clickTimestamps.push(performance.now());
    if (this.clickTimestamps.length > 100) this.clickTimestamps.shift();
    this._emit();
  };

  _onScroll = () => {
    this.scrollTimestamps.push(performance.now());
    if (this.scrollTimestamps.length > 100) this.scrollTimestamps.shift();
  };

  // ---- aggregation -----------------------------------------------------
  _emit() {
    if (this._onUpdate) this._onUpdate(this.getFeatures());
  }

  _avg(arr) {
    if (!arr.length) return 0;
    return arr.reduce((a, b) => a + b, 0) / arr.length;
  }

  _std(arr) {
    if (arr.length < 2) return 0;
    const m = this._avg(arr);
    return Math.sqrt(arr.reduce((s, x) => s + (x - m) ** 2, 0) / arr.length);
  }

  getFeatures() {
    const elapsedMin = (performance.now() - this.sessionStart) / 60000;
    const typingSpeed = elapsedMin > 0 ? this.totalKeys / elapsedMin : 0;

    const mouseSpeed = this._avg(this.mouseSpeeds);

    // Acceleration: rough approximation as speed std / mean
    const mouseAccel = mouseSpeed > 0 ? this._std(this.mouseSpeeds) / mouseSpeed : 0;

    const clickFreq = elapsedMin > 0 ? this.clickTimestamps.length / elapsedMin : 0;
    const scrollFreq = elapsedMin > 0 ? this.scrollTimestamps.length / elapsedMin : 0;

    // Movement pattern: bounded score based on path efficiency
    let movementPattern = 0;
    if (this.mousePositions.length > 2) {
      const start = this.mousePositions[0];
      const end = this.mousePositions[this.mousePositions.length - 1];
      let totalDist = 0;
      for (let i = 1; i < this.mousePositions.length; i++) {
        const a = this.mousePositions[i - 1];
        const b = this.mousePositions[i];
        totalDist += Math.sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2);
      }
      const directDist = Math.sqrt((end.x - start.x) ** 2 + (end.y - start.y) ** 2);
      movementPattern = totalDist > 0 ? Math.min(1, directDist / totalDist) : 0;
    }

    const dwell = this._avg(this.dwellTimes);
    const flight = this._avg(this.flightTimes);
    const rhythm = this._std(this.dwellTimes) > 0
      ? this._avg(this.dwellTimes) / this._std(this.dwellTimes)
      : 1;

    return {
      dwell_time:          parseFloat(dwell.toFixed(2)),
      flight_time:         parseFloat(flight.toFixed(2)),
      typing_speed:        parseFloat(typingSpeed.toFixed(2)),
      key_hold_time:       parseFloat(dwell.toFixed(2)),
      typing_rhythm:       parseFloat(rhythm.toFixed(2)),
      mouse_speed:         parseFloat(mouseSpeed.toFixed(2)),
      mouse_acceleration:  parseFloat(mouseAccel.toFixed(2)),
      click_frequency:     parseFloat(clickFreq.toFixed(2)),
      scroll_frequency:    parseFloat(scrollFreq.toFixed(2)),
      movement_pattern:    parseFloat(movementPattern.toFixed(2)),
    };
  }

  hasMinimumData() {
    return this.totalKeys >= 3 || this.mouseSpeeds.length >= 5;
  }
}

const capture = new BehavioralCapture();
export default capture;