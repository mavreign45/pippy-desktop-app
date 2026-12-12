// Loaded into KWin by the Pip backend. Sends the global pointer position to
// org.mavreign.Pip whenever it changes. The backend decides how often to use it.
function sendCursor() {
    const pos = workspace.cursorPos;
    callDBus("org.mavreign.Pip", "/cursor", "org.mavreign.Pip.Cursor", "Position",
             Math.round(pos.x) + "," + Math.round(pos.y));
}

workspace.cursorPosChanged.connect(sendCursor);
sendCursor();
