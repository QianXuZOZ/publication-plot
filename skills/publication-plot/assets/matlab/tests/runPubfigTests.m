function runPubfigTests()
%RUNPUBFIGTESTS Synthetic, side-effect-limited tests for pubfig helpers.

thisDir = fileparts(mfilename('fullpath'));
helperDir = fileparts(thisDir);
addpath(helperDir);
cleanupPath = onCleanup(@() rmpath(helperDir)); %#ok<NASGU>
outputDir = fullfile(tempdir, 'publication-plot-tests');
if ~exist(outputDir, 'dir')
    mkdir(outputDir);
end

testConfiguration();
testPaletteCatalog();
testColormapPreservation();
testLabelFormatter();
testLineAndExport(outputDir);
testSvgTextOutlineWarning(outputDir);
testMarkerToggle();
testMixedCharts();
testCjkFallback();
testPreservedSemanticText();
testStrictTimes();
fprintf('All publication-plot tests passed.\n');
end

function testConfiguration()
cfg = pubfigConfig('ieee-column', 'colorblind');
assert(abs(cfg.Width - 3.5) < 1e-12);
assert(abs(cfg.Height - 3.5 * 0.62) < 1e-12);
assert(isequal(cfg.Colors(1,:), [0 114 178] / 255));
assert(strcmp(cfg.Interpreter, 'tex'));
assert(strcmp(cfg.Language, 'zh'));
assert(any(strcmp(cfg.CjkFontName, {'SimSun', char([23435 20307])})));
assert(cfg.FontSize == 9);
assert(cfg.TitleFontSize == 10);
assert(cfg.XLabelFontSize == 9);
assert(cfg.YLabelFontSize == 9);
assert(cfg.ZLabelFontSize == 9);
assert(cfg.ColorbarFontSize == 9);
assert(cfg.AxesLineWidth == 0.75);
assert(cfg.LineWidth == 1.25);
assert(cfg.MarkerSize == 5);
assert(~cfg.AddMarkers);

cfgCustom = pubfigConfig('ieee-wide', 'vivid', ...
    'Width', 6.8, 'Height', 3.6, ...
    'FontSize', 8, 'TitleFontSize', 11, ...
    'XLabelFontSize', 12, 'YLabelFontSize', 13, ...
    'ZLabelFontSize', 14, 'ColorbarFontSize', 7, ...
    'AxesLineWidth', 0.8, 'LineWidth', 1.5, ...
    'MarkerSize', 6, 'AddMarkers', true);
assert(abs(cfgCustom.Width - 6.8) < 1e-12);
assert(abs(cfgCustom.Height - 3.6) < 1e-12);
assert(cfgCustom.XLabelFontSize == 12);
assert(cfgCustom.YLabelFontSize == 13);
assert(cfgCustom.ZLabelFontSize == 14);
assert(cfgCustom.ColorbarFontSize == 7);
assert(cfgCustom.AddMarkers);

cfgMdpi = pubfigConfig('mdpi-column', 'muted');
assert(abs(cfgMdpi.Width - 13.86 / 2.54) < 1e-12);
assert(isequal(cfgMdpi.Colors(1,:), [76 114 176] / 255));
cfgMdpiWide = pubfigConfig('mdpi-wide', 'monochrome');
assert(abs(cfgMdpiWide.Width - 18.47 / 2.54) < 1e-12);
assert(isequal(cfgMdpiWide.Colors(2,:), [56 56 56] / 255));
end

function testPaletteCatalog()
thisDir = fileparts(mfilename('fullpath'));
catalog = jsondecode(fileread(fullfile(thisDir, '..', '..', 'palette-catalog.json')));

for k = 1:numel(catalog.categorical)
    expectedName = char(string(catalog.categorical(k).name));
    [colors, canonicalName] = pubfigPalette(expectedName);
    assert(strcmp(canonicalName, expectedName));
    assert(size(colors, 2) == 3 && size(colors, 1) == numel(catalog.categorical(k).colors));
    assert(all(isfinite(colors(:))) && all(colors(:) >= 0) && all(colors(:) <= 1));
end

for k = 1:numel(catalog.continuous)
    expectedName = char(string(catalog.continuous(k).name));
    expectedRgb = catalog.continuous(k).rgb;
    [rgb, kind] = pubfigColormap(expectedName);
    assert(strcmp(kind, char(string(catalog.continuous(k).kind))));
    assert(isequal(size(rgb), [256 3]));
    assert(max(abs(rgb(:) - expectedRgb(:))) < 1e-12);
end

legacyNames = {'colorblind','vivid','muted','monochrome'};
legacyColors = {
    [0 114 178; 213 94 0; 0 158 115; 204 121 167; 230 159 0; 86 180 233; 0 0 0; 240 228 66] / 255, ...
    [0 114 189; 217 83 25; 237 177 32; 126 47 142; 119 172 48; 77 190 238; 162 20 47] / 255, ...
    [76 114 176; 221 132 82; 85 168 104; 196 78 82; 129 114 179; 147 120 96; 218 139 195; 140 140 140] / 255, ...
    [0 0 0; 56 56 56; 104 104 104; 152 152 152] / 255};
for k = 1:numel(legacyNames)
    [colors, canonicalName] = pubfigPalette(legacyNames{k});
    assert(strcmp(canonicalName, legacyNames{k}));
    assert(isequal(colors, legacyColors{k}));
    cfg = pubfigConfig('ieee-column', legacyNames{k});
    assert(isequal(cfg.Colors, legacyColors{k}));
end

for k = 1:numel(catalog.aliases)
    alias = char(string(catalog.aliases(k).alias));
    canonical = char(string(catalog.aliases(k).name));
    if any(strcmp({catalog.categorical.name}, canonical))
        [~, canonicalName] = pubfigPalette(alias);
        assert(strcmp(canonicalName, canonical));
    else
        expected = pubfigColormap(canonical);
        actual = pubfigColormap(alias);
        assert(isequal(actual, expected));
    end
end

assertThrows(@() pubfigPalette(catalog.continuous(1).name), ...
    'pubfigPalette:WrongPaletteKind');
assertThrows(@() pubfigColormap(catalog.categorical(1).name), ...
    'pubfigColormap:WrongPaletteKind');
assertThrows(@() pubfigPalette('not-a-real-palette'), 'pubfigPalette:UnknownPalette');
assertThrows(@() pubfigColormap('not-a-real-palette'), 'pubfigColormap:UnknownColormap');

[base, kind] = pubfigColormap('crameri-vik', 7);
[reversed, reverseKind] = pubfigColormap('vik-r', 7);
assert(strcmp(kind, 'diverging') && strcmp(reverseKind, kind));
expectedReversed = flipud(base);
assert(max(abs(reversed(:) - expectedReversed(:))) < 1e-12);
[fullTable, ~] = pubfigColormap('crameri-vik');
assert(max(abs(base(1,:) - fullTable(1,:))) < 1e-12);
assert(max(abs(base(end,:) - fullTable(end,:))) < 1e-12);
[singleColor, ~] = pubfigColormap('crameri-vik', 1);
[singleReverseColor, ~] = pubfigColormap('crameri-vik-r', 1);
assert(max(abs(singleColor - fullTable(1,:))) < 1e-12 && ...
    max(abs(singleReverseColor - fullTable(end,:))) < 1e-12);
assertThrows(@() pubfigColormap('crameri-vik', 0), 'pubfigColormap:InvalidSize');
assertThrows(@() pubfigColormap('crameri-vik', 2.5), 'pubfigColormap:InvalidSize');
end

function testColormapPreservation()
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
ax = axes(fig);
imagesc(ax, peaks(12));
explicitMap = pubfigColormap('crameri-batlow', 32);
colormap(ax, explicitMap);
before = colormap(ax);
pubfigApply(fig, pubfigConfig('ieee-column', 'colorblind'));
after = colormap(ax);
assert(isequal(after, before));
end

function testLabelFormatter()
assert(strcmp(pubfigLabel('time', 'ms', 'en'), 'Time (ms)'));
assert(strcmp(pubfigLabel('时间', 'ms', 'zh'), '时间/ms'));
assert(strcmp(pubfigLabel('电流', 'kA', 'zh'), '电流/kA'));
assert(strcmp(pubfigLabel('current', 'kA', 'en'), 'Current (kA)'));
assert(strcmp(pubfigLabel('current', '', 'en'), 'Current'));
assertThrows(@() pubfigLabel('time', 'ms', 'fr'), ...
    'pubfigLabel:UnsupportedLanguage');
assert(strcmp(pubfigLabel('时间', 'ms'), '时间/ms'));
assertThrows(@() pubfigLabel('', 'ms', 'en'), ...
    'pubfigLabel:MissingName');
end

function testLineAndExport(outputDir)
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
x = linspace(0, 2*pi, 80);
plot(x, sin(x), x, cos(x), x, sin(2*x));
xlabel('Time (s)');
ylabel('Amplitude (p.u.)');
title('sin(x) and related signals');
legend({'sin','cos','sin(2x)'}, 'Location', 'best');
cfg = pubfigConfig('ieee-column', 'colorblind', ...
    'TitleFontSize', 11, 'XLabelFontSize', 10, 'YLabelFontSize', 12);
pubfigApply(fig, cfg);
ax = gca();
lines = flipud(findall(ax, 'Type', 'line'));
assert(isequal(lines(1).Color, cfg.Colors(1,:)));
assert(isequal(lines(2).Color, cfg.Colors(2,:)));
assert(strcmp(lines(1).LineStyle, cfg.LineStyles{1}));
assert(strcmp(lines(2).LineStyle, cfg.LineStyles{2}));
assert(strcmp(lines(1).Marker, 'none'));
assert(ax.Title.FontSize == 11);
assert(ax.XLabel.FontSize == 10);
assert(ax.YLabel.FontSize == 12);
assert(strcmp(ax.Title.FontSizeMode, 'manual'));
assert(strcmp(ax.XLabel.FontSizeMode, 'manual'));
assert(strcmp(ax.YLabel.FontSizeMode, 'manual'));
pubfigApply(fig, cfg);
assert(isequal(lines(1).Color, cfg.Colors(1,:)));
assert(strcmp(lines(2).LineStyle, cfg.LineStyles{2}));
assert(ax.XLabel.FontSize == 10);
assert(ax.YLabel.FontSize == 12);
report = pubfigValidate(fig, cfg);
assert(report.Passed);
basePath = fullfile(outputDir, 'line-export');
generatorPath = mfilename('fullpath');
files = pubfigExport(fig, basePath, cfg, [], generatorPath);
assert(all(isfile(files)));
assert(numel(files) == 3);
assert(all(endsWith(files, [".svg", ".png", ".pdf"])));
readmePath = fullfile(outputDir, 'README.md');
assert(isfile(readmePath));
readmeText = fileread(readmePath);
assert(contains(readmeText, 'line-export.png'));
assert(contains(readmeText, [generatorPath '.m']));
pubfigExport(fig, basePath, cfg, 'png', generatorPath);
readmeText = fileread(readmePath);
marker = '<!-- pubfig-generated-image: line-export.png -->';
assert(numel(strfind(readmeText, marker)) == 1); %#ok<STREMP>
end

function testSvgTextOutlineWarning(outputDir)
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
plot(1:4, [1 3 2 4]);
chineseTime = char([hex2dec('65F6') hex2dec('95F4')]);
xlabel([chineseTime '/time (ms)']);
cfg = pubfigConfig('ieee-column', 'colorblind', 'Language', 'zh', ...
    'FontName', 'Times New Roman', 'CjkFontName', 'SimSun');
lastwarn('');
files = pubfigExport(fig, fullfile(outputDir, 'svg-outlined-text'), ...
    cfg, 'svg', mfilename('fullpath'));
[~, warningId] = lastwarn;
assert(strcmp(warningId, 'pubfigExport:SvgTextOutlined'));
svg = fileread(files(1));
assert(~isempty(regexp(svg, ...
    '<g\s[^>]*font-family[^>]*>\s*<path', 'once')));

figNoText = figure('Visible', 'off');
cleanupNoText = onCleanup(@() close(figNoText)); %#ok<NASGU>
ax = axes(figNoText);
plot(ax, 1:4, [1 3 2 4]);
axis(ax, 'off');
lastwarn('');
filesNoText = pubfigExport(figNoText, fullfile(outputDir, 'svg-paths-only'), ...
    cfg, 'svg', mfilename('fullpath'));
[~, warningIdNoText] = lastwarn;
assert(~strcmp(warningIdNoText, 'pubfigExport:SvgTextOutlined'));
svgNoText = fileread(filesNoText(1));
assert(~isempty(regexp(svgNoText, '<path', 'once')));
end

function testMarkerToggle()
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
x = linspace(0, 1, 80);
lineHandle = plot(x, sin(2*pi*x));
xlabel('Time (s)'); ylabel('Value (V)');

cfgOn = pubfigConfig('ieee-column', 'colorblind', ...
    'AddMarkers', true, 'MarkerSize', 6);
pubfigApply(fig, cfgOn);
assert(strcmp(lineHandle.Marker, cfgOn.Markers{1}));
assert(lineHandle.MarkerSize == 6);
assert(~isempty(lineHandle.MarkerIndices));
assert(numel(lineHandle.MarkerIndices) <= 8);

cfgOff = pubfigConfig('ieee-column', 'colorblind', 'AddMarkers', false);
pubfigApply(fig, cfgOff);
assert(strcmp(lineHandle.Marker, 'none'));
end

function testMixedCharts()
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
t = tiledlayout(fig, 2, 2, 'TileSpacing', 'compact');
ax1 = nexttile(t);
errorbar(ax1, 1:5, 1:5, 0.2*ones(1,5));
xlabel(ax1, 'Sample index'); ylabel(ax1, 'Value (V)');
ax2 = nexttile(t);
scatter(ax2, 1:6, [2 3 2 5 4 6]);
xlabel(ax2, 'Sample index'); ylabel(ax2, 'Value (A)');
ax3 = nexttile(t);
bar(ax3, [1 3 2; 2 1 4]);
xlabel(ax3, 'Group index'); ylabel(ax3, 'Score (p.u.)');
ax4 = nexttile(t);
yyaxis(ax4, 'left'); plot(ax4, 1:5, (1:5).^2);
yyaxis(ax4, 'right'); stairs(ax4, 1:5, 5:-1:1);
xlabel(ax4, 'Sample index'); ylabel(ax4, 'Response (p.u.)');
cfg = pubfigConfig('mdpi-wide', 'muted');
report = pubfigValidate(fig, cfg);
assert(report.Passed);
scatterHandle = findall(ax2, 'Type', 'scatter');
assert(~isempty(scatterHandle));
end

function testCjkFallback()
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
plot(1:4, [1 3 2 4]);
xText = pubfigLabel([char(hex2dec('9891')) char(hex2dec('7387'))], 'ms', 'zh');
yText = pubfigLabel([char(hex2dec('5E45')) char(hex2dec('503C'))], 'kA', 'zh');
titleText = [char(hex2dec('9AD8')) char(hex2dec('9891')) ...
    char(hex2dec('7EC6')) char(hex2dec('8282'))];
legendText = [char(hex2dec('5DE5')) char(hex2dec('51B5')) ' 1'];
xlabel(xText); ylabel(yText); title(titleText); legend({legendText});
referenceText = [char(hex2dec('9608')) char(hex2dec('503C')) ' \alpha 2 kA'];
reference = xline(2, 'Label', referenceText);
cfg = pubfigConfig('ieee-column', 'colorblind', 'Language', 'zh', ...
    'Interpreter', 'latex', ...
    'XLabelFontSize', 7, 'YLabelFontSize', 8, 'TitleFontSize', 9);
pubfigApply(fig, cfg);
ax = gca();
lgd = findall(fig, 'Type', 'legend');
assert(strcmp(ax.XLabel.Interpreter, 'tex'));
assert(strcmp(ax.YLabel.Interpreter, 'tex'));
assert(strcmp(ax.Title.Interpreter, 'tex'));
assert(strcmp(lgd.Interpreter, 'tex'));
assert(strcmp(reference.Interpreter, 'tex'));
assert(strcmp(ax.XLabel.FontName, cfg.FontName));
assert(strcmp(ax.YLabel.FontName, cfg.FontName));
assert(strcmp(ax.Title.FontName, cfg.FontName));
assert(strcmp(lgd.FontName, cfg.FontName));
assert(contains(ax.XLabel.String, ['\fontname{' cfg.CjkFontName '}']));
assert(contains(ax.XLabel.String, ['\fontname{' cfg.FontName '}']));
assert(contains(lgd.String{1}, ['\fontname{' cfg.CjkFontName '}']));
assert(contains(lgd.String{1}, ['\fontname{' cfg.FontName '}']));
assert(contains(reference.Label, '\alpha'));
assert(strcmp(ax.XLabel.FontSizeMode, 'manual'));
assert(strcmp(ax.YLabel.FontSizeMode, 'manual'));
assert(ax.XLabel.FontSize == 7);
assert(ax.YLabel.FontSize == 8);
assert(ax.Title.FontSize == 9);
firstXLabel = ax.XLabel.String;
firstLegend = lgd.String;
firstReference = reference.Label;
pubfigApply(fig, cfg);
assert(isequal(ax.XLabel.String, firstXLabel));
assert(isequal(lgd.String, firstLegend));
assert(isequal(reference.Label, firstReference));
report = pubfigValidate(fig, cfg);
assert(report.Passed);
assert(~any(contains(string(report.Warnings), 'may omit units')));
end

function testPreservedSemanticText()
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
plot(1:4, [1 2 4 3]);
xlabel('Frequency (Hz)', 'FontSize', 5, ...
    'FontSizeMode', 'manual', 'Interpreter', 'none', ...
    'Tag', 'pubfig-preserve');
ylabel('Amplitude (kA)', 'FontSize', 6, ...
    'FontSizeMode', 'manual', 'Interpreter', 'none', ...
    'Tag', 'pubfig-preserve');
cfg = pubfigConfig('ieee-column', 'colorblind', 'FontSize', 9);
pubfigApply(fig, cfg);
ax = gca();
assert(ax.XLabel.FontSize == 5);
assert(ax.YLabel.FontSize == 6);
assert(strcmp(ax.XLabel.FontSizeMode, 'manual'));
assert(strcmp(ax.YLabel.FontSizeMode, 'manual'));
assert(strcmp(ax.XLabel.Interpreter, 'none'));
assert(strcmp(ax.YLabel.Interpreter, 'none'));
end

function testStrictTimes()
fig = figure('Visible', 'off');
cleanup = onCleanup(@() close(fig)); %#ok<NASGU>
plot(1:4, [1 4 2 3]);
xlabel('Time (s)'); ylabel('Value (V)');
cfg = pubfigConfig('mdpi-column', 'muted', 'StrictTimes', true);
pubfigApply(fig, cfg);
assert(strcmp(cfg.Interpreter, 'tex'));
ax = gca();
assert(strcmp(ax.XLabel.Interpreter, 'tex'));
assert(strcmp(ax.FontName, 'Times New Roman'));
end

function assertThrows(functionHandle, expectedIdentifier)
didThrow = false;
try
    functionHandle();
catch err
    didThrow = strcmp(err.identifier, expectedIdentifier);
end
assert(didThrow, 'Expected error identifier %s.', expectedIdentifier);
end
