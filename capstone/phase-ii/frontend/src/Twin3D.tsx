import {useEffect,useRef,useState} from 'react';
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import type {Layout,Frame} from './types';
export function Twin3D({layout,frame,dark,forecast}:{layout:Layout;frame:Frame|null;dark:boolean;forecast:boolean}){
 const host=useRef<HTMLDivElement>(null),update=useRef<(f:Frame|null,forecast:boolean)=>void>(()=>{});const [error,setError]=useState('');
 useEffect(()=>{const el=host.current;if(!el)return;let renderer:THREE.WebGLRenderer;
 try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}catch{setError('WebGL unavailable on this device. Use 2D plan instead.');return;}
 setError('');const scene=new THREE.Scene();scene.background=new THREE.Color(dark?'#14232a':'#e8efee');const camera=new THREE.PerspectiveCamera(45,1,.1,150);camera.position.set(layout.width*.66,Math.max(layout.width,layout.height)*1.15,layout.height*1.1);const controls=new OrbitControls(camera,renderer.domElement);controls.target.set(0,0,0);controls.enableDamping=true;controls.maxPolarAngle=Math.PI*.49;controls.minDistance=8;controls.maxDistance=65;
 scene.add(new THREE.HemisphereLight(0xeefbff,0x50605e,2.1));const sunlight=new THREE.DirectionalLight(0xffffff,2.0);sunlight.position.set(10,20,8);scene.add(sunlight);
 renderer.setPixelRatio(Math.min(devicePixelRatio,2));el.appendChild(renderer.domElement);const resize=()=>{const w=el.clientWidth,h=el.clientHeight;renderer.setSize(w,h);camera.aspect=w/Math.max(h,1);camera.updateProjectionMatrix()};const ro=new ResizeObserver(resize);ro.observe(el);resize();
 const tileGeometry=new THREE.BoxGeometry(.97,.12,.97),wallGeometry=new THREE.BoxGeometry(.98,.95,.98),sphereGeometry=new THREE.SphereGeometry(.15,12,10);const floorMat=new THREE.MeshStandardMaterial({color:dark?'#304449':'#d9e7e1',roughness:.85});const wallMat=new THREE.MeshStandardMaterial({color:dark?'#647980':'#79918d',roughness:.9});const exitMat=new THREE.MeshStandardMaterial({color:'#12a882'});const stairMat=new THREE.MeshStandardMaterial({color:'#8c79cf'});const humanMat=new THREE.MeshStandardMaterial({color:'#42baf1',emissive:'#054762'});const limitedMat=new THREE.MeshStandardMaterial({color:'#ffbd4b',emissive:'#503005'});
 const pos=(i:number)=>[i%layout.width-layout.width/2+.5,Math.floor(i/layout.width)-layout.height/2+.5];const tiles:THREE.Mesh[]=[];
 layout.cells.forEach((cell,i)=>{const [x,z]=pos(i);const wall=cell==='wall';const material=wall?wallMat:cell==='accessible-exit'?exitMat:cell==='exit'||cell==='stairs'?stairMat:floorMat.clone();const mesh=new THREE.Mesh(wall?wallGeometry:tileGeometry,material);mesh.position.set(x,wall?.45:0,z);scene.add(mesh);tiles[i]=mesh});
 const agents=new Map<number,THREE.Mesh>();update.current=(f,showForecast)=>{layout.cells.forEach((c,i)=>{if(c!=='floor')return;const mat=tiles[i].material as THREE.MeshStandardMaterial;const value=showForecast?(f?.forecast[i]||0):(f?.hazard[i]||0);mat.color.set(dark?'#304449':'#d9e7e1').lerp(new THREE.Color(showForecast?'#b18aff':'#e55f42'),Math.min(1,value*1.3));if(f?.blocked.includes(i))mat.color.set('#b84257')});
  const current=new Set<number>();const count=new Map<number,number>();for(const a of f?.agents||[]){current.add(a.id);let mesh=agents.get(a.id);if(!mesh){mesh=new THREE.Mesh(sphereGeometry,a.restricted?limitedMat:humanMat);agents.set(a.id,mesh);scene.add(mesh)}const [x,z]=pos(a.cell);const n=count.get(a.cell)||0;count.set(a.cell,n+1);mesh.position.set(x+((n%2)*.3-.15),.24,z+((Math.floor(n/2)%2)*.3-.15));}
  agents.forEach((m,id)=>{if(!current.has(id)){scene.remove(m);agents.delete(id)}})
 };update.current(frame,forecast);
 let animation=0;function draw(){controls.update();renderer.render(scene,camera);animation=requestAnimationFrame(draw)}draw();
 return()=>{cancelAnimationFrame(animation);ro.disconnect();controls.dispose();renderer.dispose();scene.traverse(o=>{if(o instanceof THREE.Mesh){o.geometry.dispose();if(Array.isArray(o.material))o.material.forEach(m=>m.dispose());else o.material.dispose()}});renderer.domElement.remove();update.current=()=>{}};
 },[layout,dark]);
 useEffect(()=>update.current(frame,forecast),[frame,forecast]);
 return <div ref={host} className="twin3d">{error&&<div className="webgl-fallback">{error}</div>}<div className="orbit-label">Drag to orbit · Scroll to zoom · Right drag to pan</div></div>;
}
