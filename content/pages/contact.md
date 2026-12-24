# Contact

- <p>Email: <button type="button" id="email" data-code="Z2p1bDFhbkBwcm90b24ubWU=">Show address</button></p>
- GitHub: [gjul1an](https://github.com/gjul1an)

<script>
const button = document.getElementById('email');
button.addEventListener('click', () => {
  const address = atob(button.dataset.code);
  const link = document.createElement('a');
  link.href = 'mailto:' + address;
  link.textContent = address;
  button.replaceWith(link);
});
</script>