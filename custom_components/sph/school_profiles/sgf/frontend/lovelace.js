// Stadtgymnasium Frankfurt: local teacher-directory overrides.
// Published default names are resolved server-side by the school profile.
export default {
  teachers: {
    entity: "sensor.sgf_kollegium",
    attribute: "lehrer",
    descriptionLabels: ["lehrer", "lehrkraft", "verantwortlich"]
  }
};
