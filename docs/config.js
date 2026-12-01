// Settings for the Hifz Path web app.
window.HIFZ_CONFIG = {
  // Address of the tajweed checking server (see server/README.md). Leave empty to turn tajweed checking off.
  tajweedApi: "https://omh7766-hifz-path-tajweed.hf.space",
  // Firebase project used for accounts and syncing progress between devices.
  // These values identify the project; they are not secrets. Access is limited by the Firestore rules in firebase/firestore.rules.
  firebase: {
    apiKey: "AIzaSyDEer2tL3VuYdXCmmxPucKVkoyz_fmfy6U",
    authDomain: "hifz-path-85fc7.firebaseapp.com",
    projectId: "hifz-path-85fc7",
    storageBucket: "hifz-path-85fc7.firebasestorage.app",
    messagingSenderId: "1071140655201",
    appId: "1:1071140655201:web:62d452dcf80670be4e1a20"
  }
};
