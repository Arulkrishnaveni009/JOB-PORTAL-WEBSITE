document.addEventListener("DOMContentLoaded", function () {
  const forms = document.querySelectorAll("form[data-validate]");

  forms.forEach(function (form) {
    form.addEventListener("submit", function (e) {
      const required = form.querySelectorAll("[required]");
      let valid = true;

      required.forEach(function (field) {
        if (!field.value.trim()) {
          valid = false;
          field.style.borderColor = "#ef4444";
        } else {
          field.style.borderColor = "";
        }
      });

      const password = form.querySelector('input[name="password"]');
      if (password && password.value.length > 0 && password.value.length < 6) {
        valid = false;
        alert("Password must be at least 6 characters.");
      }

      const fileInput = form.querySelector('input[type="file"][required]');
      if (fileInput && fileInput.files.length === 0) {
        valid = false;
        alert("Please select a resume file to upload.");
      }

      if (!valid) {
        e.preventDefault();
        if (!fileInput || fileInput.files.length > 0) {
          alert("Please fill in all required fields.");
        }
      }
    });
  });

  const fileInputs = document.querySelectorAll('input[type="file"]');
  fileInputs.forEach(function (input) {
    input.addEventListener("change", function () {
      const allowed = ["pdf", "doc", "docx"];
      const file = input.files[0];
      if (!file) return;

      const ext = file.name.split(".").pop().toLowerCase();
      if (!allowed.includes(ext)) {
        alert("Only PDF, DOC, and DOCX files are allowed.");
        input.value = "";
      } else if (file.size > 5 * 1024 * 1024) {
        alert("File size must be under 5 MB.");
        input.value = "";
      }
    });
  });
});
