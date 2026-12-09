<!-- filename: documentation.vue -->

<template>

<nav class="help-links" aria-label="Liens du projet">
  <a
    class="circle"
    href="https://github.com/dhesdin/sae_s5_vrag_crop"
    target="_blank"
    rel="noopener"
    aria-label="Dépôt GitHub"
    title="Dépôt GitHub"
  >
    <i class="bi bi-github" aria-hidden="true"></i>
  </a>
  <a
    class="circle"
    href="https://dhesdin.github.io/sae_s5_vrag_crop/"
    target="_blank"
    rel="noopener"
    aria-label="Documentation"
    title="Documentation"
  >
    <p>?</p>
  </a>
</nav>

</template>



<style lang="css">

.help-links {
  position: absolute;
  right: 1.5rem;
  bottom: 1.5rem;
  display: flex;
  align-items: center;
  gap: .75rem;
}

.circle {
  width: 50px;
  height: 50px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-ink);
  color: var(--color-ink);
  font-size: 1.25rem;
  text-decoration: none;
  transition: all .5s;
}

.circle p {
  font-size: 1rem;
}

.circle:hover {
  border-color: var(--color-violet);
  box-shadow: 0 8px 20px rgba(113, 56, 214, .18);
  transform: translateY(-5px);
  /* box-shadow: white 0px 20px 30px -10px; */
}

</style>
