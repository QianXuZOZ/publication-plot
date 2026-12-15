function catalog = pubfigLoadPaletteCatalog(errorPrefix)
%PUBFIGLOADPALETTECATALOG Load the bundled palette catalog beside this helper.

if nargin < 1 || isempty(errorPrefix)
    errorPrefix = 'pubfigPalette';
end

helperDir = fileparts(mfilename('fullpath'));
localPath = fullfile(helperDir, 'palette-catalog.json');
parentPath = fullfile(helperDir, '..', 'palette-catalog.json');
if isfile(localPath)
    catalogPath = localPath;
elseif isfile(parentPath)
    catalogPath = parentPath;
else
    error([errorPrefix ':CatalogMissing'], ...
        'Could not find palette-catalog.json beside the MATLAB helpers or in their parent assets folder.');
end

try
    catalog = jsondecode(fileread(catalogPath));
catch err
    error([errorPrefix ':InvalidCatalog'], ...
        'Could not read palette catalog "%s": %s', catalogPath, err.message);
end

if ~isstruct(catalog) || ~all(isfield(catalog, {'schema_version','categorical','continuous','aliases'}))
    error([errorPrefix ':InvalidCatalog'], ...
        'Palette catalog must contain schema_version, categorical, continuous, and aliases fields.');
end
if ~isnumeric(catalog.schema_version) || ~isscalar(catalog.schema_version) || ...
        ~isfinite(catalog.schema_version) || catalog.schema_version ~= 1
    error([errorPrefix ':InvalidCatalog'], ...
        'Unsupported palette catalog schema_version; expected 1.');
end

validateCollection(catalog.categorical, {'name','colors'}, 'categorical', errorPrefix);
validateCollection(catalog.continuous, {'name','kind','rgb'}, 'continuous', errorPrefix);
validateCollection(catalog.aliases, {'alias','name'}, 'aliases', errorPrefix);
end

function validateCollection(value, requiredFields, collectionName, errorPrefix)
if isempty(value)
    return;
end
if ~isstruct(value) || ~all(isfield(value, requiredFields))
    error([errorPrefix ':InvalidCatalog'], ...
        'The %s collection has an invalid structure.', collectionName);
end
end
