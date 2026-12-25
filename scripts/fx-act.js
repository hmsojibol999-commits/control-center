/* FX.act: make a character act on a thing. Load: <script src="lib/fx-act.js"></script> (works on any three.js objects).
   FX.act.face(obj, target)  turn obj (yaw only) so its +z front looks at target.
   FX.act.reach(upper, lower, hand, target, {bend: [x,y,z]})  two-bone arm/leg: upper = shoulder joint, lower = elbow joint
     (child of upper), hand = object at the end (child of lower). bend = world direction the elbow points. Call it in seek
     AFTER posing the body. Returns false when the target is out of reach (move the body closer). Uniform scale only.
     Animated rigged model: in seek do mixer.stopAllAction(); action.reset().play(); mixer.setTime(t); then
     reach(..., {posed: true}). CC0 animated humans: github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0
     (.glb; bones load as upperarmr, lowerarmr, handr / ...l; 76 clips such as Walking_A, Idle).
   Both are pure per frame. Verify with window.CHECKS: CHECK.touch(hand, knob), CHECK.facing(body, knob). */
(function () {
  const FX = (window.FX = window.FX || {});
  const world = (o) => { o.updateWorldMatrix(true, false); return new o.position.constructor().setFromMatrixPosition(o.matrixWorld); };
  const worldQ = (o) => o.getWorldQuaternion(new o.quaternion.constructor());

  function face(obj, target) {
    const to = world(target).sub(world(obj));
    let yaw = Math.atan2(to.x, to.z);
    if (obj.parent) {
      const front = new obj.position.constructor(0, 0, 1).applyQuaternion(worldQ(obj.parent));
      yaw -= Math.atan2(front.x, front.z);
    }
    obj.rotation.set(0, yaw, 0);
  }

  // turn joint so that the direction joint->from becomes joint->to (world space)
  function swing(joint, from, to) {
    const at = world(joint);
    const turn = new joint.quaternion.constructor().setFromUnitVectors(from.clone().sub(at).normalize(), to.clone().sub(at).normalize());
    const parent = joint.parent ? worldQ(joint.parent) : new joint.quaternion.constructor();
    joint.quaternion.copy(parent.invert().multiply(turn.multiply(worldQ(joint))));
  }

  function reach(upper, lower, hand, target, o = {}) {
    for (const j of o.posed ? [] : [upper, lower]) {  // start from the rest pose, so a frame never depends on the one before
      if (!j.userData.rest) j.userData.rest = j.quaternion.clone();
      j.quaternion.copy(j.userData.rest);
    }
    const s = world(upper), goal = world(target);
    const a = world(lower).distanceTo(s), b = world(hand).distanceTo(world(lower));
    const dir = goal.clone().sub(s), far = dir.length();
    dir.normalize();
    const d = Math.min(a + b - 1e-4, Math.max(Math.abs(a - b) + 1e-4, far));
    const cos = Math.max(-1, Math.min(1, (a * a + d * d - b * b) / (2 * a * d)));
    const pole = new s.constructor(...(o.bend || [0, -1, 0]));
    pole.addScaledVector(dir, -pole.dot(dir));
    if (pole.lengthSq() < 1e-8) pole.set(1, 0, 0).addScaledVector(dir, -dir.x);
    pole.normalize();
    const elbow = s.clone().addScaledVector(dir, a * cos).addScaledVector(pole, a * Math.sqrt(1 - cos * cos));
    swing(upper, world(lower), elbow);
    swing(lower, world(hand), s.clone().addScaledVector(dir, d));
    return Math.abs(far - d) < 1e-3;
  }

  FX.act = {face, reach};
})();
