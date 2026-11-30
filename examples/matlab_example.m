% Minimal MATLAB integration using the bundled helper.
% For a separate project, copy assets/matlab/*.m, assets/palette-catalog.json,
% and assets/palette-licenses/ beside your plotting helper and add that folder
% to the MATLAB path. The catalog must remain beside the copied helpers.

exampleDir = fileparts(mfilename('fullpath'));
repoRoot = fileparts(exampleDir);
addpath(fullfile(repoRoot, 'assets', 'matlab'));

time_ms = linspace(0, 40, 401);
current_ka = [ ...
    0.45 * sin(2 * pi * 50 * time_ms / 1000); ...
    0.35 * sin(2 * pi * 50 * time_ms / 1000 + pi / 4)];
labels = {'工况 A', '工况 B'};

language = 'zh';
cfg = pubfigConfig('ieee-column', 'ggsci-aaas', ...
    'Language', language, 'FontName', 'Times New Roman', ...
    'CjkFontName', 'SimSun', 'Interpreter', 'tex');

fig = figure('Color', 'w');
ax = axes(fig);
hold(ax, 'on');
for k = 1:size(current_ka, 1)
    plot(ax, time_ms, current_ka(k, :), 'DisplayName', labels{k});
end
hold(ax, 'off');
xlabel(ax, pubfigLabel('时间', 'ms', language));
ylabel(ax, pubfigLabel('电流', 'kA', language));
legend(ax, 'Location', 'best');

report = pubfigValidate(fig, cfg);
if ~isempty(report.Warnings)
    disp(report.Warnings);
end
output = fullfile(exampleDir, 'output', 'current');
files = pubfigExport(fig, output, cfg, ["svg", "png", "pdf"], mfilename('fullpath'));
disp(files);
