import { exportToSvg } from '@excalidraw/excalidraw';

window.renderScene = async (scene) => {
  const svg = await exportToSvg({
    elements: scene.elements,
    appState: {
      ...scene.appState,
      exportBackground: true,
      exportWithDarkMode: false,
      viewBackgroundColor: (scene.appState && scene.appState.viewBackgroundColor) || '#ffffff',
    },
    files: scene.files || {},
    exportPadding: 24,
  });
  return svg.outerHTML;
};
