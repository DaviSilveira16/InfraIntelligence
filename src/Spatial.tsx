import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
export type MeshData = {
  vertices: number[];
  indices: number[];
  name: string;
  waitStatus?: "within" | "above";
};
const waitColors = { within: "#248a6a", above: "#dc6336" };
export default function Spatial({
  meshes,
  focus,
}: {
  meshes: MeshData[];
  focus: string;
}) {
  const mount = useRef<HTMLDivElement>(null);
  const highlight = useRef<(id: string) => void>(() => {});
  const [error, fail] = useState(false);
  useEffect(() => {
    const el = mount.current!;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    } catch {
      fail(true);
      return;
    }
    const scene = new THREE.Scene();
    scene.add(new THREE.AmbientLight(0xffffff, 1.5));
    const light = new THREE.DirectionalLight(0xffffff, 1.65);
    light.position.set(1, -2, 3);
    scene.add(light);
    const camera = new THREE.PerspectiveCamera(45, 1, 0.01, 1000000);
    camera.up.set(0, 0, 1);
    el.append(renderer.domElement);
    const controls = new OrbitControls(camera, renderer.domElement);
    const group = new THREE.Group();
    const box = new THREE.Box3();
    const pt = new THREE.Vector3();
    for (const m of meshes) {
      for (let i = 0; i < m.vertices.length; i += 3)
        box.expandByPoint(pt.fromArray(m.vertices, i));
    }
    const center = box.getCenter(new THREE.Vector3());
    let selected = "",
      cursor = 0,
      frame = 0;
    function load() {
      const stop = Math.min(cursor + 16, meshes.length);
      while (cursor < stop) {
        const m = meshes[cursor++];
        const geometry = new THREE.BufferGeometry();
        geometry.setAttribute(
          "position",
          new THREE.Float32BufferAttribute(
            m.vertices.map((v, i) => v - center.getComponent(i % 3)),
            3,
          ),
        );
        geometry.setIndex(m.indices);
        const opacity = selected && selected !== m.name ? 0.17 : 1;
        const material = m.waitStatus
          ? new THREE.MeshLambertMaterial({
              color: waitColors[m.waitStatus],
              side: THREE.DoubleSide,
              transparent: true,
              opacity,
            })
          : new THREE.MeshNormalMaterial({
              side: THREE.DoubleSide,
              flatShading: true,
              transparent: true,
              opacity,
            });
        if (m.waitStatus) geometry.computeVertexNormals();
        const object = new THREE.Mesh(geometry, material);
        object.name = m.name;
        group.add(object);
      }
      paint();
      if (cursor < meshes.length) frame = requestAnimationFrame(load);
    }
    scene.add(group);
    highlight.current = (id) => {
      selected = meshes.some((m) => m.name === id) ? id : "";
      for (const obj of group.children)
        if (obj instanceof THREE.Mesh)
          obj.material.opacity = selected && selected !== obj.name ? 0.17 : 1;
      paint();
    };
    frame = requestAnimationFrame(load);
    const size = Math.max(0.1, box.getSize(new THREE.Vector3()).length());
    camera.position.set(size, -size, size * 0.7);
    controls.update();
    function paint() {
      renderer.render(scene, camera);
    }
    const observer = new ResizeObserver(() => {
      renderer.setSize(el.clientWidth, 360);
      camera.aspect = el.clientWidth / 360;
      camera.updateProjectionMatrix();
      paint();
    });
    observer.observe(el);
    controls.addEventListener("change", paint);
    return () => {
      cancelAnimationFrame(frame);
      highlight.current = () => {};
      observer.disconnect();
      controls.dispose();
      group.children.forEach((c) => {
        if (c instanceof THREE.Mesh) {
          c.geometry.dispose();
          c.material.dispose();
        }
      });
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [meshes]);
  useEffect(() => highlight.current(focus), [meshes, focus]);
  return (
    <div ref={mount} className="map">
      {error && <p>WebGL indisponível neste navegador.</p>}
    </div>
  );
}
