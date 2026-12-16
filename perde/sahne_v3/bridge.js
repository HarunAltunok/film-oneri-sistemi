window.stageAPI = {
  title: (i) => F[i].title,
  run(p, hide = []) {
    window.lastPool = null;
    const list = rankFilms(p, hide);
    const ids = list.map((c) => c.i),
      last = list[9];
    if (!window.lastPool || !last) return { ids };
    const represented = new Set(
      list.slice(0, 9).flatMap((c) => c.contribution.map((a) => a[0])),
    );
    const need = last.contribution
      .map((a) => a[0])
      .filter((i) => !represented.has(i));
    const options = window.lastPool
      .slice(0, 20)
      .filter(
        (c) =>
          !ids.slice(0, 9).includes(c.i) &&
          need.every((i) => c.contribution.some((a) => a[0] === i)),
      );
    return { ids, options: [last, ...options].map((c) => c.i) };
  },
};
function portrait() {
  window.parent.personal([...choices], [...seen]);
}
