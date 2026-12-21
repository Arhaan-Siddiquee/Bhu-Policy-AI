// Run with node --experimental-strip-types --test tests/gis.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { parseLayer, defaults, buildMap } from '../lib/gis.ts';

const csv = text => parseLayer(text, 'example.csv');
const geo = data => parseLayer(JSON.stringify(data), 'example.geojson');
const states = parseLayer(readFileSync(new URL('../public/india-states.geojson', import.meta.url),'utf8'), 'states.geojson');

test('the bundled NWIC boundaries cover all 36 entries and match their codes', () => {
  const data = csv('State code,Area\n' + states.rows.map(r => r.fields['State ID'] + ',0').join('\n'));
  const result = buildMap(data, defaults(data), states);
  assert.equal(result.map.features.length, 36);
  assert.equal(result.missing, 0);
  assert.deepEqual(result.map.breaks,[0]);
});

test('quoted values, UTF-8 BOM, longitude first, invalid rows and original properties', () => {
  const layer = csv('\uFEFFname,Latitude,Lng,value,area_id\r\n"A, B",15.28,74.14,"1,23,456",001\r\nBad,,20,10,2\r\nBad,91,0,20,3\r\nValid,0,0,,4');
  const result = buildMap(layer, defaults(layer));
  assert.equal(result.skipped.length,2);
  assert.deepEqual(result.map.features[0].geometry.coordinates,[74.14,15.28]);
  assert.equal(result.map.features[0].properties.name,'A, B');
  assert.equal(result.map.features[0].properties.value,123456);
  assert.equal(result.map.features[1].properties.value,null);
  assert.deepEqual(result.exportData().features[0].properties, layer.rows[0].fields);
});

test('skip both duplicate rows, unknown states and former split UTs', () => {
  const data = csv('State or UT,Count\nTamil Nadu,1\nTN,2\nOther,3\nDaman and Diu,4\nAndaman and Nicobar Islands,5\nArunachal Pradesh,6\nDadra and Nagar Haveli and Daman and Diu,7');
  const result = buildMap(data, defaults(data),states);
  assert.equal(result.skipped.length,4);
  assert.deepEqual(result.map.features.map(f => f.properties.value),[5,6,7]);
});

test('join to a selected field rejects repeated and missing boundary keys', () => {
  const data = csv('Code,Metric\n35,0\n28,3\n000,1');
  const config = {...defaults(data),mode:'join',csvKey:'Code',geoKey:'State ID'};
  const boundaries = {...states,rows:[...states.rows,states.rows[0]]};
  const result = buildMap(data,config,boundaries);
  assert.match(result.skipped[0],/ambiguous/);
  assert.equal(result.map.features.length,1);
  assert.equal(result.map.features[0].geometry,states.rows[1].geometry);
});

test('reject broken CSV, missing fields, invalid coordinates and projected CRS', () => {
  assert.throws(() => csv('Lat,lat\n1,2'),/unique/);
  assert.throws(() => csv('Name,Value\n"two,3'),/quotes/);
  assert.throws(() => csv('a,b\n1,2,3'),/field count/);
  const unknown = csv('Name,Population\nIndia,1');
  assert.throws(() => buildMap(unknown, defaults(unknown)),/Select two/);
  const feature = geometry => ({ type:'Feature',geometry, properties:{} });
  const layer = geo({type:'FeatureCollection',features:[
    feature({type:'Point',coordinates:[180.1,20]}),
    feature({type:'LineString',coordinates:[[75,12],[76,13]]}),
    feature({type:'Polygon',coordinates:[[[0,0],[1,0],[1,1],[0,1]]]}),
    feature(null)
  ]});
  assert.equal(buildMap(layer,defaults(layer)).skipped.length,3);
  assert.throws(() => geo({type:'FeatureCollection',crs:{properties:{name:'EPSG:7755'}}}),/WGS84/);
});
