import assert from 'node:assert/strict';
import {inspectPanels} from './validate-cover-panels.mjs';
for(const [gap,pass] of [[-5,false],[0,false],[3,false],[23,false],[24,true],[32,true]]){
 const x=inspectPanels({canvas:[1080,1920],panels:[{id:'a',role:'title',bounds:[10,10,500,200]},{id:'b',role:'support',bounds:[10,200+gap,500,300+gap]}]});assert.equal(x.passed,pass,`gap ${gap}`);
}
assert.equal(inspectPanels({canvas:[2160,3840],panels:[{id:'a',role:'title',bounds:[0,0,1000,400]},{id:'b',role:'support',bounds:[0,447,1000,600]}]}).passed,false);
assert.equal(inspectPanels({canvas:[1080,1920],panels:[]}).passed,true);
console.log('PASS: overlap, touching, old 3px gap, boundary and scale cases');
