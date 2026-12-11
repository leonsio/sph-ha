import test from 'node:test';
import assert from 'node:assert/strict';
import viko from '../custom_components/sph/school_profiles/viko/frontend/lovelace.js';

test('viko frontend profile can be imported and points to its teacher entity', () => {
  assert.equal(viko.teachers.entity, 'sensor.viko_kollegium');
  assert.equal(viko.teachers.attribute, 'lehrer');
  assert.ok(viko.teachers.descriptionLabels.includes('lehrkraft'));
  assert.equal(viko.weekBadges, undefined);
});
